"""The Market Analyzer keeps the worlds' markets apart (part C of work item
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session, section 7 of its spec).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import sqlite3
from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, LONGEST, Row, Visit, Visits
from leafpeek.plugins.market_analyzer.worlds import Worlds, counts_for
from test_market_analyzer import row, shop
from test_market_checks import ONE_ROW, days, kept
from test_market_checks import visited as checked_on
from test_market_page import DAY, visits_of

WINDIA, ZENITH = "Windia", "Zenith"


def opal(price=800, count=5, sold=False):
    return Row("Opal", None, "Etc", price, 1, count, sold)


def seen(store, world, when, *rows, seller="Seller D", finished=True, own=None):
    """One visit written as the plugin writes it, with its sales against the visit before."""
    from leafpeek.plugins.market_analyzer.visits import compare
    visit = Visit(seller, "Made-up wares", world, None, "Free Market <1>", when, when, Counter(rows), player=None if own is None else seller if own else "Somebody Else")
    sales, was = compare(store.previous(visit), visit.rows)
    store.write(visit, finished, sales, was)
    return visit


# Which world a visit counts for

@pytest.mark.parametrize("server, known, expected", [
    (None, set(), None), (None, {WINDIA}, WINDIA), (None, {WINDIA, ZENITH}, None),
    (WINDIA, {WINDIA}, WINDIA), (WINDIA, {WINDIA, ZENITH}, WINDIA), (WINDIA, {ZENITH}, WINDIA)])
def test_a_visit_counts_for_its_own_world_or_the_only_one_its_seller_was_seen_in(server, known, expected):
    assert counts_for(server, known) == expected


def test_a_world_s_prices_count_its_own_visits_and_those_of_sellers_never_seen_in_a_world():
    worlds = Worlds([("In both", WINDIA, 1), ("In both", ZENITH, 2), ("In one", WINDIA, 3)])
    counted = [(seller, server) for seller in ("In both", "In one", "In none") for server in (None, WINDIA, ZENITH) if worlds.within(WINDIA, seller, server)]
    assert counted == [("In both", WINDIA), ("In one", None), ("In one", WINDIA), ("In none", None), ("In none", WINDIA)]
    assert all(worlds.within(None, seller, server) for seller in ("In both", "In one", "In none") for server in (None, WINDIA, ZENITH))
    assert worlds.newest == WINDIA and Worlds([]).newest is None


# One shop (criterion 11)

@pytest.mark.parametrize("before, now, found", [
    (None, WINDIA, True), (WINDIA, None, True), (WINDIA, WINDIA, True), (None, None, True), (WINDIA, ZENITH, False), (ZENITH, WINDIA, False)])
def test_a_visit_with_a_world_and_one_without_are_one_shop_and_two_worlds_are_two(before, now, found):
    store = Store(":memory:")
    seen(store, before, 100, opal(count=5))
    seen(store, now, 200, opal(count=2))
    assert [(s["each"], s["items"]) for s in store.sales("Opal")] == [(800, 3)] * found
    assert [bool(store.previous(Visit("Seller D", "", now, None, None, 300, 300)))] == [True]
    store = kept(checked_on(1, ONE_ROW, server=before))
    assert days(store, checked_on(2, server=now)) == [1] * found


@pytest.mark.parametrize("now, expected", [(WINDIA, [3]), (ZENITH, [2]), (None, [4, 1])])
def test_the_visits_without_a_world_beside_two_known_ones_are_a_shop_of_their_own(now, expected):
    store = kept(*(checked_on(day, ONE_ROW, server=server) for day, server in ((1, None), (2, ZENITH), (3, WINDIA), (4, None))))
    assert days(store, checked_on(5, server=now)) == expected


def test_the_last_visit_before_is_the_newest_of_both_kinds():
    store = Store(":memory:")
    for when, server, count in ((1, WINDIA, 9), (2, None, 7), (3, WINDIA, 6), (4, None, 4)):
        seen(store, server, when, opal(count=count))
    assert [s["items"] for s in store.sales("Opal")] == [2, 1, 2]
    assert store.previous(Visit("Seller D", "", WINDIA, None, None, 5, 5)) == Counter([opal(count=4)])
    assert store.previous(Visit("Seller E", "", WINDIA, None, None, 5, 5)) is None


def test_a_world_that_this_visit_is_the_first_to_know_counts_before_it_is_stored():
    """Seen in Zenith so far. In Windia the visits without a world are nobody's, so nothing is a sale."""
    store = Store(":memory:")
    seen(store, None, 1, opal(count=9))
    seen(store, ZENITH, 2, opal(count=9))
    assert store.previous(Visit("Seller D", "", None, None, None, 3, 3)) is not None
    assert store.previous(Visit("Seller D", "", WINDIA, None, None, 3, 3)) is None


def test_the_old_price_of_throwing_stars_is_that_of_the_shop_s_visit_before_whatever_its_world_was():
    stars = {"id": 2_070_003, "category": "Use", "per_bundle": 700, "count": 700, "sold": False}
    store = Store(":memory:")
    for when, server, price in ((1, None, 700_000), (2, WINDIA, 600_000), (3, ZENITH, 500_000)):
        seen(store, server, when, Row("Kumbi Throwing Stars", stars["id"], "Use", price, 700, 700, False))
        if when == 2:
            assert [r["was"] for r in store.listings("Kumbi Throwing Stars")] == [700_000, None]
    assert [r["was"] for r in store.listings("Kumbi Throwing Stars")][0] is None


# What was seen sold (criterion 11a)

def given_worlds(store, *worlds):
    """The visits' worlds, as another program would write them."""
    for number, world in enumerate(worlds, 1):
        store._db.execute("update visits set server = ? where id = ?", (world, number))
    store._db.commit()
    store._every = store._worlds_kept = None


@pytest.mark.parametrize("worlds", [(None, None, None), (None, WINDIA, None), (WINDIA, None, None), (WINDIA, WINDIA, WINDIA), (None, None, ZENITH)])
def test_a_piece_seen_sold_with_and_without_a_world_is_one(worlds):
    store = visits_of((1, "AB", (1,)), (2, "aB"), (3, "aB")).store
    given_worlds(store, *worlds)
    world, = {counts_for(one, set(worlds) - {None}) for one in worlds}
    assert [(one["visit"], one["rows"], one["server"], one["check"] is not None) for one in store.sold("Blue Avenger")] == [(2, 1, world, True)]


def test_a_piece_sold_in_each_of_two_worlds_is_two_and_the_visits_of_neither_stand_apart():
    store = visits_of((1, "aB"), (2, "aB"), (3, "aB")).store
    given_worlds(store, WINDIA, ZENITH, None)
    assert [(one["visit"], one["server"]) for one in store.sold("Blue Avenger")] == [(3, None), (2, ZENITH), (1, WINDIA)]
    assert [one["visit"] for one in store.sold("Blue Avenger", 2 * DAY)] == [3, 2]


# Another program's writes, and older versions

def test_a_world_that_another_program_writes_counts_at_the_next_question(tmp_path):
    store, other = Store(tmp_path / "scans.sqlite3"), sqlite3.connect(tmp_path / "scans.sqlite3")
    seen(store, None, 1, opal())
    seen(store, ZENITH, 2, opal(), seller="Seller E")
    assert store.newest_world() == ZENITH and store.previous(Visit("Seller D", "", ZENITH, None, None, 3, 3)) is not None
    other.execute("update visits set server = ? where id = 1", (WINDIA,))
    other.commit()
    assert store.previous(Visit("Seller D", "", ZENITH, None, None, 3, 3)) is None
    other.close()
    store.close()
    reading = Store.read_only(tmp_path / "scans.sqlite3")
    assert reading.newest_world() == ZENITH
    reading.close()


def test_a_visit_the_database_took_back_teaches_no_world():
    store = Store(":memory:")
    assert store.newest_world() is None
    visit = Visit("Seller D", "", WINDIA, None, None, 1, 1, Counter([opal()]))
    with pytest.raises(AttributeError):
        store.write(visit, True, [None], {})
    assert store.newest_world() is None
    store.write(visit, True, [], {})
    assert store.newest_world() == WINDIA


# While a shop is open

def look(visits, now, world, seller="Seller A", count=5):
    return visits.see(shop([row("Opal", 800, count)], seller), {"server": world}, now)


@pytest.mark.parametrize("first, then, whole", [(None, WINDIA, WINDIA), (WINDIA, None, WINDIA), (None, None, None)])
@pytest.mark.parametrize("closed", [False, True])
def test_a_world_learned_or_lost_during_a_visit_or_just_after_it_goes_on_with_it(first, then, whole, closed):
    visits = Visits()
    look(visits, 0, first)
    visit = visits.open
    if closed:
        visits.see(None, {"server": first}, 1)
        assert [(v is visit, ended) for v, ended in visits.see(None, {"server": then}, 1 + GONE)] == [(True, True)]
    written = look(visits, 10 + GONE, then)
    assert visits.open is visit and visit.server == whole and [(v.server, ended) for v, ended in written] == [(whole, False)]


@pytest.mark.parametrize("closed", [False, True])
def test_another_world_is_another_shop_at_once(closed):
    visits = Visits()
    look(visits, 0, WINDIA)
    first = visits.open
    if closed:
        visits.see(None, {}, 1)
        visits.see(None, {}, 1 + GONE)
    look(visits, 5, ZENITH)
    assert visits.open is not first and (first.server, visits.open.server) == (WINDIA, ZENITH)
    visits.see(None, {}, 6)
    visits.see(None, {}, 6 + GONE)
    look(visits, 10, WINDIA)
    assert visits.open is first  # each goes on with its own


@pytest.mark.parametrize("known, goes_on", [(set(), True), ({WINDIA}, True), ({ZENITH}, False), ({WINDIA, ZENITH}, False)])
def test_a_visit_that_ended_just_now_goes_on_only_where_both_count_for_one_world(known, goes_on):
    """A visit without a world of a seller known in Zenith counts for Zenith, so it is not made one of Windia."""
    visits = Visits(known=lambda seller: known)
    look(visits, 0, None)
    first = visits.open
    visits.see(None, {}, 1)
    visits.see(None, {}, 1 + GONE)
    look(visits, 5, WINDIA)
    assert (visits.open is first) is goes_on and first.server == (WINDIA if goes_on else None)
    assert JOIN > 5 and LONGEST > 5


def test_a_part_of_the_own_shop_has_the_world_learned_before_it_began():
    visits, own = Visits(), {"character": "Hero A"}
    for now, world, count in ((0, None, 5), (1, None, 5), (2, WINDIA, 4), (3, WINDIA, 4)):
        visits.see(shop([row("Opal", 800, count)], "Hero A", top=True), {"server": world, **own}, now)
    assert visits.open.started == 2 and visits.open.server == WINDIA
