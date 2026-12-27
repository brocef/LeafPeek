"""The Market Analyzer keeps the worlds' markets apart (part C of work item
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session, section 7 of its spec).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import sqlite3
from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.helpers.shop_slots import TOP
from leafpeek.plugin import Area, Value
from leafpeek.plugins.market_analyzer import main, prices, verdict
from leafpeek.plugins.market_analyzer.page import NO_WORLD, Page
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, LONGEST, Row, Sale, Visit, Visits
from leafpeek.plugins.market_analyzer.worlds import Worlds, counts_for
from test_market_analyzer import Game, row, shop
from test_market_checks import ONE_ROW, Shop, days, kept
from test_market_checks import visited as checked_on
from test_market_page import DAY, NOW, Clock, visits_of
from test_market_row_values import drawn_at, told
from test_market_scroll_overlay import Hover, avenger_rows, box_area, described
from test_price_command import ASK, PRICES, run

WINDIA, ZENITH = "Windia", "Zenith"


def opal(price=800, count=5, sold=False):
    return Row("Opal", None, "Etc", price, 1, count, sold)


def seen(store, world, when, *rows, seller="Seller D", finished=True, own=None):
    """One visit written as the plugin writes it, with its sales against the visit before."""
    from leafpeek.plugins.market_analyzer.visits import compare, sold_since
    visit = Visit(seller, "Made-up wares", world, None, "Free Market <1>", when, when, Counter(rows), player=None if own is None else seller if own else "Somebody Else")
    visit.checks.pages = 1
    visit.checks.hold({(TOP, k): row for k, row in enumerate(rows)})
    before = store.previous(visit)
    store.write(visit, finished, sold_since(before, visit), compare(before and before.rows, visit.rows)[1])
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
    assert store.previous(Visit("Seller D", "", WINDIA, None, None, 5, 5)).rows == Counter([opal(count=4)])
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
    seen(store, None, 1.5, opal())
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


# Each world's own prices (criteria 11a and 11b)

def market(store, world, each, sellers="ABC", when=NOW - 100, name="Opal"):
    """Shops that have an item for sale and one sold, each at one price: three of them make both of its market values."""
    for number, letter in enumerate(sellers):
        visit = Visit(f"Seller {letter}", "Made-up wares", world, None, "Free Market <1>", when + number, when + number,
                      Counter([Row(name, None, "Etc", each, 1, 5, False), Row(name, None, "Etc", each, 1, 0, True)]))
        store.write(visit, True, [], {})


def both(store, world, **given):
    return [value and (value.price, value.how) for value in prices.values(store, "Opal", NOW, world=world, **given)]


def test_three_sellers_in_each_of_two_worlds_give_two_values_and_never_one_of_six():
    store = Store(":memory:")
    market(store, WINDIA, 1000)
    market(store, ZENITH, 3000)  # sellers of the same names
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        assert both(store, world) == [(each, "sold in 3 shops"), (each, "listed by 3 shops")]
        assert both(store, world, leave_out="Seller A") == [None, None]
        assert prices.low(store, "Opal", NOW, world=world).price == each
        found = prices.item(store, "Opal", NOW, world)
        assert {line["each"] for line in found["listings"]} == {each} and found["summary"]["seen_listed"] == found["summary"]["seen_sold"] == 3
    assert len(store.listings("Opal")) == 12 and store.listing_count() == 12  # what is no price stays whole


def test_leaving_a_seller_out_in_one_world_leaves_the_one_of_that_name_in_the_other():
    store = Store(":memory:")
    market(store, WINDIA, 1000, "ABCD")
    market(store, ZENITH, 3000, "BCDE")
    assert both(store, WINDIA, leave_out="Seller A") == [(1000, "sold in 3 shops"), (1000, "listed by 3 shops")]
    assert both(store, ZENITH, leave_out="Seller A") == [(3000, "sold in 4 shops"), (3000, "listed by 4 shops")]


def test_two_shops_in_each_world_give_no_value():
    store = Store(":memory:")
    market(store, WINDIA, 1000, "AB")
    market(store, ZENITH, 1000, "CD")
    assert both(store, WINDIA) == both(store, ZENITH) == [None, None] and None not in both(store, None)


def test_the_visits_of_sellers_never_seen_in_a_world_count_in_each_and_those_of_one_seen_in_two_in_none():
    store = Store(":memory:")
    market(store, None, 1000, "ABC")
    assert both(store, WINDIA) == both(store, ZENITH) == both(store, None) == [(1000, "sold in 3 shops"), (1000, "listed by 3 shops")]
    seen(store, WINDIA, NOW - 50, seller="Seller A")
    assert both(store, WINDIA) == both(store, None) and both(store, ZENITH) == [None, None]  # it counts for Windia now
    seen(store, ZENITH, NOW - 40, seller="Seller A")
    assert both(store, WINDIA) == both(store, ZENITH) == [None, None]


def test_a_seller_with_both_kinds_of_visits_is_one_of_the_three_shops():
    store = Store(":memory:")
    market(store, None, 1000, "AB")
    market(store, WINDIA, 1000, "A", when=NOW - 50)
    assert both(store, WINDIA) == [None, None]
    market(store, WINDIA, 1000, "C", when=NOW - 50)
    assert both(store, WINDIA) == [(1000, "sold in 3 shops"), (1000, "listed by 3 shops")]


def test_noticed_sales_and_the_own_last_price_are_of_one_world():
    store = Store(":memory:")
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        for when, count in ((1, 5), (2, 3)):
            seen(store, world, when, opal(each, count), own=True)
    page = Page(store, Clock(2))
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        assert [(s["each"], s["items"]) for s in store.sales("Opal", world=world)] == [(each, 2)]
        assert prices.own_last(store, "Opal", world).low == each
        page.world = world
        assert page._own_last("Opal", 2).message()["price"] == each
    assert len(store.sales("Opal")) == 2


def test_sales_noticed_in_the_other_world_make_no_value():
    store = Store(":memory:")
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        for letter in "ABC":
            store.write(Visit(f"Seller {letter}", "", world, None, None, NOW - 100, NOW - 100), True, [Sale("Opal", None, "Etc", each, 1)], {})
    page = Page(store, Clock())
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        assert both(store, world)[0] == (each, "sold in 3 shops")
        assert prices.item(store, "Opal", NOW, world)["summary"]["average_sold"] == each
        page.world = world
        assert page._figures({"name": "Opal", "seen": NOW})[0].message() == {"price": each, "note": "seen sold 3 times"}


def test_the_pieces_of_equipment_are_of_one_world():
    store = visits_of((1, "aB", (1, 2)), (2, "aB", (), {"seller": "Seller E"})).store
    given_worlds(store, WINDIA, ZENITH)
    for world, visit in ((WINDIA, 1), (ZENITH, 2)):
        found = prices.pieces(store, "Blue Avenger", 0.0, world=world)
        assert [[one["visit"] for one in some] for some in found] == [[visit], [visit]]
        assert {line["visit"] for some in prices.checked(store, "Blue Avenger", 2 * DAY, world).history.values() for line in some} == {visit}
    page = Page(store, Clock(2 * DAY))
    for world, visit in ((WINDIA, 1), (ZENITH, 2), (WINDIA, 1)):  # what was read of the one is kept, and never given for the other
        page.world = world
        assert {line["visit"] for some in page.checked("Blue Avenger").history.values() for line in some} == {visit}


def test_a_store_opened_for_reading_only_gives_each_world_its_own(tmp_path):
    store = Store(tmp_path / "scans.sqlite3")
    market(store, WINDIA, 1000)
    market(store, ZENITH, 3000)
    store.close()
    reading = Store.read_only(tmp_path / "scans.sqlite3")
    assert both(reading, WINDIA)[1] == (1000, "listed by 3 shops") and both(reading, reading.newest_world())[1] == (3000, "listed by 3 shops")
    reading.close()


def test_the_price_command_takes_the_world_of_the_last_visit_that_has_one(tmp_path, capsys):
    path = tmp_path / "plugin-data" / "market_analyzer" / "scans.sqlite3"
    path.parent.mkdir(parents=True)
    store = Store(path)
    from time import time
    for world, times in ((ZENITH, 5), (WINDIA, 1)):
        for name, each in PRICES.items():
            for letter in "ABC":
                store.write(Visit(f"Shop {letter}", "t", world, None, None, time() - 90, time() - 90, Counter([Row(name, None, "Use", each * times, 1, 1, False)])), True, [], {})
    store.write(Visit("Shop D", "t", None, None, None, time() - 80, time() - 80), True, [], {})
    store.close()
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 0 and "2.16M (2,162,633)" in out


# No price of the other world after a change (criterion 11c)

def items_on(page):
    """The page's figures of an item in full and in the list."""
    page.search("Opal")
    full = page.parts()[4].message()
    page.everything()
    listed = page.parts()[4].message()
    return [cell.get("price") for part in (full, listed) for table in part["parts"] if table["type"] == "table" and "Listed" in table["columns"]
            for cells in table["rows"] for cell in [cells["cells"][table["columns"].index("Listed")]]]


def test_the_page_shows_the_other_world_s_prices_at_once():
    store = Store(":memory:")
    market(store, WINDIA, 1000)
    market(store, ZENITH, 3000)
    page = Page(store, Clock())
    for world, each in ((WINDIA, 1000), (ZENITH, 3000), (WINDIA, 1000)):  # nothing is written and no time passes
        page.world = world
        assert items_on(page) == [each, each]
        assert "Newest listings" == page.parts()[5].title and page.parts()[5].message()["parts"][0]["total"] == 12


def test_an_item_in_full_changes_with_the_world():
    store = Store(":memory:")
    market(store, WINDIA, 1234)
    market(store, ZENITH, 3777)
    page = Page(store, Clock())
    page.search("Opal")
    for world, each, other in ((WINDIA, "1234", "3777"), (ZENITH, "3777", "1234")):
        page.world = world
        said = str(page.parts()[4].message())
        assert each in said and other not in said


def of_shops(game, **given):
    """What stands beside a row of another player's shop."""
    game.area = Area(100, 50, 512, 400, "", 1)
    return told(drawn_at(game, row("Opal", 1500), seller="Seller Z", **given))


def test_without_a_known_world_the_prices_are_those_of_the_last_visit_that_has_one():
    game = Game(now=NOW)
    market(game.store, None, 1000, "ABC")
    assert of_shops(game) == ["+50%", "1,500, market sold 1,000"]
    market(game.store, WINDIA, 1000, "DEF")
    market(game.store, ZENITH, 3000, "GHIJ")
    market(game.store, None, 3000, "K")  # it has none, so it does not say which
    assert of_shops(game) == ["-50%", "1,500, market sold 3,000"]
    assert game.analyzer.world == ZENITH and game.analyzer.page.world == ZENITH


# Taking the world (criterion 11c)

class World:
    """Pictures that say on which world the player is: `world`, as the core keeps it, out of sight during play."""
    world = None

    def state(self, value, **given):
        state = replace(super().state(value, **given), picture_time=self.now)
        if self.world is not None:
            state.values["server"] = Value(self.world, self.now - 3000, False)
        return state


class Entered(World, Game):
    pass


def stored(game):
    return game.store._db.execute("select seller, server, finished from visits order by id").fetchall()


def test_a_visit_has_the_world_that_is_out_of_sight_during_play():
    game = Entered()
    game.world = WINDIA
    game.visit([row("Opal", 800)])
    assert stored(game) == [("Seller A", WINDIA, 1)]


def test_a_world_known_today_and_not_yesterday_goes_on_with_the_shop_s_sales():
    game = Entered()
    game.visit([row("Opal", 800, 5)], wait=JOIN + 1)
    game.world = WINDIA
    game.visit([row("Opal", 800, 2)], wait=JOIN + 1)
    game.world = None  # started after the game again
    game.visit([row("Opal", 800, 1)], wait=JOIN + 1)
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(800, 3), (800, 1)]
    game.world = ZENITH
    game.visit([row("Opal", 800, 0, sold=True)])
    assert len(game.store.sales("Opal")) == 2 and [server for _, server, _ in stored(game)] == [None, WINDIA, None, ZENITH]


def test_a_world_learned_while_the_shop_is_open_keeps_its_sales_and_is_stored():
    game = Entered()
    game.visit([row("Opal", 800, 5)], wait=JOIN + 1)
    for world in (None, WINDIA, None):
        game.world = world
        game.show(shop([row("Opal", 800, 2)]), 11)  # 11 seconds: written again each time
    assert stored(game) == [("Seller A", None, 1), ("Seller A", WINDIA, 0)]
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(800, 3)]


class Travelled(World, Shop):
    pass


@pytest.mark.parametrize("worlds", [(None, None, WINDIA), (WINDIA, None, WINDIA), (None, WINDIA, None), (WINDIA, WINDIA, None), (None, WINDIA, WINDIA)])
def test_the_checks_of_an_earlier_visit_stay_when_the_world_is_learned_or_lost(worlds):
    """Yesterday's world, today's at first, and later in the same visit."""
    shop = Travelled()
    shop.world, *today = worlds
    shop.come(1, "ABC", True)
    for world in today:
        shop.world = world
        assert shop.come(2, "ABC", stay=True) == [1, 2, 3]
    assert shop.rows_of("select count(*) from visits") == [(2,)]


def test_checks_stay_while_the_database_refuses_the_question_for_the_learned_world(monkeypatch):
    shop = Travelled()
    shop.come(1, "ABC", True)
    shop.come(2, "ABC", stay=True)
    real, shop.world = shop.store.earlier, WINDIA

    def refuses(visit):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(shop.store, "earlier", refuses)
    assert shop.come(2, "ABC", stay=True) == [1, 2, 3]
    monkeypatch.setattr(shop.store, "earlier", real)
    assert shop.come(2, "ABC", stay=True) == [1, 2, 3]


def test_a_check_of_the_shop_of_that_name_in_the_other_world_is_not_taken_over():
    shop = Travelled()
    shop.world = ZENITH
    shop.come(1, "ABC", True)
    assert shop.come(2, "ABC", stay=True) == [1, 2, 3]
    shop.leave()
    shop.world = WINDIA
    assert shop.come(3, "ABC") == [None] * 3


def test_a_shop_known_in_zenith_and_seen_without_a_world_asks_again_once_it_is_windia_s():
    shop = Travelled()
    shop.world = ZENITH
    shop.come(1, "ABC", True)
    shop.world = None
    assert shop.come(2, "ABC", stay=True) == [1, 2, 3]
    shop.world = WINDIA
    assert shop.come(2, "ABC", stay=True) == [None] * 3


def test_the_prices_beside_a_row_are_those_of_the_world_the_player_is_on():
    game = Entered(now=NOW)
    market(game.store, WINDIA, 1000)
    market(game.store, ZENITH, 3000)
    for world, expected in ((WINDIA, ["+50%", "1,500, market sold 1,000"]), (ZENITH, ["-50%", "1,500, market sold 3,000"]), (WINDIA, ["+50%", "1,500, market sold 1,000"])):
        game.world = world  # no time passes, so what is kept would still count
        assert of_shops(game) == expected
        assert [one["sold"].price for one in game.analyzer._page["rows"]] == [1000 if world == WINDIA else 3000]
        assert game.analyzer.low("Opal", None).price == (1000 if world == WINDIA else 3000)


def test_the_page_forgets_the_shop_of_the_other_world_and_its_prices():
    game = Entered(now=NOW)
    market(game.store, WINDIA, 1000)
    market(game.store, ZENITH, 3000)
    game.world = WINDIA
    of_shops(game)
    assert "1000" in str(game.page()[3])
    game.world = ZENITH
    game.show(None)
    assert game.analyzer._page["open"] is False and "1000" not in str(game.page()[3])


def test_the_groups_of_equipment_have_the_prices_of_the_world_the_player_is_on():
    store = visits_of((1, "aB", (1, 2)), (2, "aB", (1, 2), {"seller": "Seller E"})).store
    given_worlds(store, WINDIA, ZENITH)
    game = Entered(store, now=3 * DAY)
    found = {}
    for world in (WINDIA, ZENITH, WINDIA):
        game.world = world
        game.show(None)
        some = {group: game.analyzer.group(group, None) for group in game.analyzer.page.checked("Blue Avenger").groups if group is not None}
        assert some and found.setdefault(world, some) == some
    seen_at = [{few.seen for prices_of in found[world].values() for few in prices_of.few if few is not None} for world in (WINDIA, ZENITH)]
    assert seen_at[0] and seen_at[1] and not seen_at[0] & seen_at[1]


def test_while_the_records_cannot_be_read_the_world_stays():
    game = Entered(now=NOW)
    market(game.store, WINDIA, 1000)
    game.show(None)
    game.store.unread, game.store._unread_since = "database is locked", game.now
    game.show(None)
    assert game.analyzer.world == WINDIA


def test_the_own_last_price_beside_a_row_is_of_the_world_the_player_is_on():
    game = Entered(now=NOW)
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        seen(game.store, world, NOW - 50, opal(each), seller="Hero A", own=True)
    for world, each in ((WINDIA, "1,000"), (ZENITH, "3,000"), (WINDIA, "1,000")):
        game.world = world
        assert of_shops(game, values=False, deals=False) == [f"yours {each}"]


def test_the_verdict_on_a_hovered_piece_is_of_the_world_the_player_is_on(monkeypatch):
    asked = []
    monkeypatch.setattr(main.verdict, "judge", lambda *given: asked.append((given[7]("Opal").price, given[8]("Opal").price)) or verdict.Clean())
    hover = Hover(Store(":memory:"))
    market(hover.analyzer.store, WINDIA, 1000)
    market(hover.analyzer.store, ZENITH, 3000)
    monkeypatch.setattr(hover.analyzer.store, "write", lambda *given: None)  # else each write begins what is kept again
    for world in (WINDIA, ZENITH, WINDIA):
        monkeypatch.setattr(main, "_world", lambda state, world=world: world)
        hover.twice(avenger_rows(), described(), box_area(1, 30))
    assert asked == [(1000, 1000), (3000, 3000)]


def test_a_visit_of_a_seller_known_in_the_other_world_is_not_made_one_of_this_world():
    game = Entered()
    game.world = ZENITH
    game.visit([row("Opal", 800, 5)], wait=JOIN + 1)
    game.world = None
    game.visit([row("Opal", 800, 5)])
    game.world = WINDIA
    game.visit([row("Opal", 800, 2)])
    assert [server for _, server, _ in stored(game)] == [ZENITH, None, WINDIA] and game.store.sales("Opal") == []


# The world of the open shop, while the player's is not known

def test_while_the_world_is_unknown_a_shop_has_the_prices_of_the_only_world_its_seller_was_seen_in():
    """Else a row 50% too dear in its own market would look like a bargain."""
    game = Entered(now=NOW)
    market(game.store, WINDIA, 1000, "ABCZ")
    market(game.store, ZENITH, 3000, "DEF")
    page = game.analyzer.page
    for _ in range(2):  # from one shop to the next and back
        assert of_shops(game) == ["+50%", "1,500, market sold 1,000"]
        assert (game.analyzer.world, page.world, page.assumed) == (WINDIA, WINDIA, False)
        assert [one["sold"].price for one in game.analyzer._page["rows"]] == [1000]
        assert told(drawn_at(game, row("Opal", 1500), seller="Seller D")) == ["-", "1,500, market -"]  # two others sold it in Zenith, and three in Windia
        assert (page.world, page.assumed) == (ZENITH, False)
    game.show(None, GONE + 1)
    game.show(None)
    game.show(None)
    assert (game.analyzer.world, page.world, page.assumed) == (ZENITH, ZENITH, True)  # no shop is open: the last visit that has one


def test_the_verdict_and_the_own_price_are_of_the_seller_s_world_while_the_player_s_is_unknown(monkeypatch):
    asked = []
    monkeypatch.setattr(main.verdict, "judge", lambda *given: asked.append((given[7]("Opal").price, given[8]("Opal").price)) or verdict.Clean())
    hover = Hover(Store(":memory:"))
    store = hover.analyzer.store
    market(store, WINDIA, 1000)
    seen(store, WINDIA, NOW - 90, seller="Seller Q")
    market(store, ZENITH, 3000)
    for world, each in ((WINDIA, 1000), (ZENITH, 3000)):
        seen(store, world, NOW - 50, opal(each), seller="Hero A", own=True)
    monkeypatch.setattr(hover.analyzer, "_seller", lambda value: "Seller Q")
    hover.twice(avenger_rows(), described(), box_area(1, 30))
    assert asked == [(1000, 1000)] and hover.analyzer.own_last("Opal").low == 1000


@pytest.mark.parametrize("known, expected", [((), (ZENITH, True)), ((WINDIA,), (WINDIA, False)), ((WINDIA, ZENITH), (ZENITH, True))])
def test_only_a_seller_seen_in_one_world_says_which_it_is(known, expected):
    game = Entered(now=NOW)
    for world in known:
        seen(game.store, world, NOW - 300, seller="Seller Z")
    seen(game.store, ZENITH, NOW - 200, seller="Seller Y")
    of_shops(game)
    assert (game.analyzer.world, game.analyzer.page.assumed) == expected


def test_a_shop_keeps_the_world_it_was_opened_in_when_that_is_lost_and_while_it_is_out_of_sight():
    game = Entered(now=NOW)
    for world in (WINDIA, ZENITH):
        seen(game.store, world, NOW - 300, seller="Seller Z")
    game.world = WINDIA
    of_shops(game)
    game.world = None
    of_shops(game)
    assert (game.analyzer.world, game.analyzer.page.assumed) == (WINDIA, False)
    game.show(None)  # for less than GONE
    assert game.analyzer.world == WINDIA and game.analyzer._page["open"]


def test_a_shop_whose_seller_does_not_read_has_the_prices_of_the_last_world():
    game = Entered(now=NOW)
    seen(game.store, WINDIA, NOW - 300, seller="Seller Z")
    seen(game.store, ZENITH, NOW - 200, seller="Seller Y")
    of_shops(game)
    assert game.analyzer.world == WINDIA
    game.show(shop([row("Garnet", 5)], None, "Other wares"))
    assert (game.analyzer.world, game.analyzer.page.assumed) == (ZENITH, True)


def test_the_world_the_player_is_on_comes_before_the_seller_s():
    game = Entered(now=NOW)
    seen(game.store, WINDIA, NOW - 300, seller="Seller Z")
    game.world = ZENITH
    of_shops(game)
    assert (game.analyzer.world, game.analyzer.page.assumed) == (ZENITH, False)


# What the page says of the world

def texts(part):
    """Every text of a message."""
    if isinstance(part, dict):
        return [text for value in part.values() for text in texts(value)]
    return [text for value in part for text in texts(value)] if isinstance(part, list) else [part] if isinstance(part, str) else []


def in_full(page, name="Opal"):
    page.search(name)
    return texts(page.parts()[4].message())


def newest_where(page):
    return [line["cells"][4] for line in page.parts()[5].message()["parts"][0]["rows"]]


@pytest.mark.parametrize("recorded", [(None,), (WINDIA,), (None, WINDIA)])
def test_the_page_names_no_world_until_two_are_on_record(recorded):
    store = Store(":memory:")
    for world in recorded:
        market(store, world, 1000)
    page = Page(store, Clock())
    page.world, page.assumed = store.newest_world(), True
    said = [*texts([part.message() for part in page.parts()]), *in_full(page), *in_full(page, "Garnet")]
    assert not [text for text in said if WINDIA in text or "World" in text or "assumed" in text]
    assert "The last 7 days, every shop's prices, for one" in said and "Ch ? · Free Market <1>" in said


def test_with_two_worlds_the_page_names_the_one_its_prices_are_of():
    store = Store(":memory:")
    market(store, ZENITH, 3000, "D", name="Garnet")
    market(store, WINDIA, 1000)
    market(store, WINDIA, 1000, "A", name="Garnet")
    market(store, WINDIA, 1000, "E", name="Topaz")
    page = Page(store, Clock())
    page.world = ZENITH
    assert "Not listed in Zenith in the last 7 days." in in_full(page) and "not seen in your shop in Zenith" in in_full(page)
    assert "No prices in Zenith in this time" in in_full(page) and "In Zenith, the last 7 days, every shop's prices, for one" in in_full(page)
    page.everything()
    assert {"label": "Prices from", "value": "Zenith"} in page.parts()[1].message()["pairs"]
    assert any(text.startswith("“Sold”, “Listed” and “Lowest now” are of the last 7 days in Zenith, and") for text in texts(page.parts()[4].message()))
    page.assumed = True  # nothing else changes
    assert {"label": "Prices from", "value": "Zenith (assumed): yours was not read, so the last one known"} in page.parts()[1].message()["pairs"]
    assert "In Zenith (assumed), the last 7 days, every shop's prices, for one" in in_full(page) and "Not listed in Zenith in the last 7 days." in in_full(page)


def test_the_open_shop_says_of_which_world_its_market_values_are():
    game = Entered(now=NOW)
    market(game.store, WINDIA, 1000)
    of_shops(game)
    assert not any(WINDIA in text for text in texts(game.page()[3]))
    market(game.store, ZENITH, 3000)
    of_shops(game)
    assert any("Market value: the last 7 days in Zenith (assumed), without this shop's own prices." in text for text in texts(game.page()[3]))
    game.world = WINDIA
    of_shops(game)
    assert any("Market value: the last 7 days in Windia, without this shop's own prices." in text for text in texts(game.page()[3]))


def test_equipment_says_of_which_world_its_pieces_are():
    store = visits_of((1, "aB", (1, 2)), (2, "B", (1,), {"seller": "Seller E"})).store
    given_worlds(store, WINDIA, ZENITH)
    page = Page(store, Clock(2 * DAY))
    page.world = ZENITH
    said = in_full(page, "Blue Avenger")
    assert "In Zenith, the last 30 days, every shop's prices for one piece with these stats" in said
    assert "No checked piece with these stats was seen sold in Zenith." in said and "No unchecked row in Zenith in the last 30 days." in said
    page._done, page.world = page._done + 1, "Elsewhere"
    said = in_full(page, "Blue Avenger")
    assert "No checked piece with these stats was listed in Elsewhere in the last 30 days." in said
    assert any("was checked in Elsewhere in the last 30 days." in text for text in said)


def test_the_newest_listings_say_in_which_world_each_shop_counts():
    store = Store(":memory:")
    for when, (seller, world) in enumerate((("In one", None), ("In one", ZENITH), ("In both", WINDIA), ("In both", ZENITH), ("In both", None), ("In none", None))):
        seen(store, world, NOW - 100 + when, opal(), seller=seller)
    page = Page(store, Clock())
    assert newest_where(page) == [f"{world} · Ch ? · Free Market <1>" for world in (NO_WORLD, NO_WORLD, ZENITH, WINDIA, ZENITH, ZENITH)]


def test_the_page_stays_whole_while_the_worlds_cannot_be_read():
    game = Entered(now=NOW)
    market(game.store, WINDIA, 1000)
    market(game.store, ZENITH, 3000)
    game.show(None)
    game.store.unread, game.store._unread_since = "database is locked", game.now
    assert len(game.page()) == 6


def test_the_price_command_names_the_world_once_two_are_on_record(tmp_path, capsys):
    path = tmp_path / "plugin-data" / "market_analyzer" / "scans.sqlite3"
    path.parent.mkdir(parents=True)
    from time import time
    for world, named in ((WINDIA, False), (ZENITH, True)):
        store = Store(path)
        for name, each in PRICES.items():
            for letter in "ABC":
                store.write(Visit(f"Shop {letter}", "t", world, None, None, time() - 90, time() - 90, Counter([Row(name, None, "Use", each, 1, 1, False)])), True, [], {})
        store.close()
        code, out = run(capsys, *ASK, "--data", str(tmp_path))
        assert code == 0 and ("World: " in out) is named
    assert "World: Zenith, the last one known (each world has its own prices)\n" in out


# A world that is no text

def broken(store, number):
    store._db.execute("update visits set server = cast(x'57ff' as text) where id = ?", (number,))
    store._db.commit()
    store._every = store._worlds_kept = None


def test_a_stored_world_that_is_no_valid_text_stops_no_visit_from_being_saved():
    """Another program wrote it while this one runs."""
    store = Store(":memory:")
    seen(store, WINDIA, 1, opal())
    seen(store, WINDIA, 2, opal(), seller="Seller E")
    broken(store, 2)
    assert store.newest_world() == WINDIA and store.worlds() == {WINDIA} and store.worlds_of("Seller E") == frozenset()
    seen(store, None, 3, opal(count=2))
    assert [s["items"] for s in store.sales("Opal")] == [3]


def test_a_seller_that_is_no_valid_text_does_not_either():
    store = Store(":memory:")
    seen(store, WINDIA, 1, opal())
    seen(store, ZENITH, 2, opal(), seller="Seller E")
    store._db.execute("update visits set seller = cast(x'57ff' as text) where id = 2")
    store._worlds_kept = None
    assert store.newest_world() == WINDIA and store.worlds_of("Seller D") == {WINDIA}


def test_after_the_next_start_such_a_visit_has_no_world_and_counts(tmp_path):
    store = Store(tmp_path / "scans.sqlite3")
    seen(store, WINDIA, 1, opal())
    seen(store, ZENITH, 2, opal(count=4), seller="Seller E")
    broken(store, 2)
    store.close()
    store = Store(tmp_path / "scans.sqlite3")
    assert [one["server"] for one in store.listings("Opal")] == [None, WINDIA]
    seen(store, WINDIA, 3, opal(count=1), seller="Seller E")
    assert [s["items"] for s in store.sales("Opal", world=WINDIA)] == [3]
    store.close()


# Known limits, written down in the spec

def test_a_sale_noticed_without_a_world_leaves_the_prices_once_the_name_is_seen_in_both():
    store = Store(":memory:")
    for when, (world, count) in enumerate(((WINDIA, 10), (None, 5), (WINDIA, 5)), 1):
        seen(store, world, when, opal(count=count))
    assert [s["items"] for s in store.sales("Opal", world=WINDIA)] == [5]
    seen(store, ZENITH, 4, opal(count=5))
    assert store.sales("Opal", world=WINDIA) == [] and len(store.sales("Opal")) == 1
