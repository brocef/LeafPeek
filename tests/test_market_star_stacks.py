"""Throwing stars are sold as whole stacks, so their price is the price of a stack, however many stars it holds (work item
2026-12-25-market-analyzer-a-stack-of-throwing-stars-counts-as-one-item-in-prices-however-many-stars-it-holds).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.page import VERDICT
from leafpeek.plugins.market_analyzer.stacks import priced_as, whole_stack
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import IN_PLACE, OTHERWISE, Row, Visit, change, compare
from leafpeek.tables import items
from test_market_analyzer import Game, _close, _short, row, shop
from test_market_page import NOW, drawn, of, on_sale, open_shop, shop_of, shown, visited
from test_market_row_values import drawn_at, game_with, told

KUMBI, MOKBI = "Kumbi Throwing Stars", "Mokbi Throwing Stars"
STARS = {"id": 2_070_003, "category": "Use"}
GONE = {**STARS, "count": 0, "sold": True}  # a sold stack that says 1 for its price
SOLD_FORMS = pytest.mark.parametrize("says", [1, 700, 300])  # what sold stacks say in the owner's records: 1, all the stars they held, or another number
WHOLE = 730_000


def holds(stars):
    return {**STARS, "per_bundle": stars, "count": stars}


def stack(stars, price=WHOLE, item=STARS["id"]):
    return Row(KUMBI, item, "Use", price, stars, stars, False)


def sold(price=WHOLE, stars=1, item=STARS["id"]):
    return Row(KUMBI, item, "Use", price, stars, 0, True)


def seen(name, price, **given):
    """A row as the reader gives it."""
    return {**row(name, price, given.get("count", 1), given.get("per_bundle", 1), given.get("sold", False), given.get("category", "Use")), "id": given.get("id")}


# The rule (criterion 1)

@pytest.mark.parametrize("item, whole", [(2_069_999, False), (2_070_000, True), (2_070_003, True), (2_079_999, True), (2_080_000, False), (None, False)])
def test_only_the_numbers_of_throwing_stars_are_sold_as_a_whole_stack(item, whole):
    assert whole_stack(item) is whole and priced_as(item, 700) == (1 if whole else 700)
    assert stack(700, 7000, item).each == (7000 if whole else 10) and stack(700, 7000, item).items == (1 if whole else 700 * 700)


def test_the_item_table_has_nothing_but_what_is_thrown_among_these_numbers():
    found = {one.name for one in items.table() for number in one.ids if whole_stack(number)}
    assert {KUMBI, MOKBI, "Icicle", "Steely Throwing Knives"} <= found
    assert not [name for name in found if "Arrow" in name or "Potion" in name]


class Unknown:
    """Equal to nothing, as None is, and counts what it is compared with."""
    asked = 0

    def _no(self, other):
        self.asked += 1
        return False

    __eq__ = __lt__ = __le__ = __gt__ = __ge__ = _no
    __hash__ = None


def test_the_rule_does_not_walk_through_all_the_numbers():
    """It is asked for every row read from the records. `None in range(...)` compares None with each of the 10,000 numbers."""
    item = Unknown()
    assert not whole_stack(item) and item.asked <= 2


# What was sold (criteria 2 and 3)

@SOLD_FORMS
def test_a_stack_seen_for_sale_and_then_sold_is_one_sale_at_its_whole_price(says):
    sales, was = compare(Counter({stack(700): 1}), Counter({sold(stars=says): 1}))
    assert [(s.each, s.items, s.id) for s in sales] == [(WHOLE, 1, STARS["id"])] and was == {}


def test_two_of_three_stacks_sold_are_two_whatever_they_held():
    sales, _ = compare(Counter({stack(700): 2, stack(64): 1}), Counter({stack(64): 1, sold(): 2}))
    assert [(s.each, s.items) for s in sales] == [(WHOLE, 2)]


def test_fewer_stars_than_before_are_no_sale_and_no_new_price():
    assert compare(Counter({stack(700): 1}), Counter({stack(650): 1})) == ([], {})
    assert compare(Counter({stack(700): 1}), Counter({stack(650, 600_000): 1})) == ([], {(KUMBI, 600_000): WHOLE})  # another price is


def test_a_row_without_a_number_and_a_bundle_of_arrows_are_compared_as_before():
    for item in (None, 2_060_000):
        assert [(s.each, s.items) for s in compare(Counter({stack(100, 1000, item): 1}), Counter({sold(1000, 100, item): 1}))[0]] == [(10, 10_000)]
        assert compare(Counter({stack(100, 1000, item): 1}), Counter({stack(50, 1000, item): 1})) == ([], {(KUMBI, 20): 10})


def test_a_place_whose_stack_sold_still_shows_the_same_row():
    assert {change([stack(700)], [sold(stars=says)]) for says in (1, 300, 700)} == {change([stack(700)], [stack(650)])} == {IN_PLACE}
    assert change([stack(700)], [sold(1)]) == OTHERWISE
    assert change([stack(700, item=None)], [stack(650, item=None)]) == OTHERWISE


@SOLD_FORMS
def test_another_player_s_shop_visited_twice_shows_one_sale(says):
    game, gone = Game(), {**GONE, "per_bundle": says}
    game.visit([seen(KUMBI, WHOLE, **holds(700))], [seen(KUMBI, WHOLE, **holds(700))])
    game.now += 1000
    game.visit([seen(KUMBI, WHOLE, **gone)], [seen(KUMBI, WHOLE, **gone)])
    assert [(s["each"], s["items"]) for s in game.store.sales(KUMBI)] == [(WHOLE, 1)]


@SOLD_FORMS
def test_a_stack_sold_in_the_own_shop_while_it_is_open_is_one_sale(says):
    game, opal = Game(), seen("Opal", 800, count=5)
    _short(game, opal, seen(KUMBI, WHOLE, **holds(700)), times=5)
    _short(game, seen("Opal", 800, count=4), seen(KUMBI, WHOLE, **{**GONE, "per_bundle": says}))
    _close(game)
    assert [(s["each"], s["items"]) for s in game.store.sales(KUMBI)] == [(WHOLE, 1)]
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(800, 1)]  # what sold meanwhile counts too


@pytest.mark.parametrize("says", [1, 650, 300])
def test_one_of_two_stacks_sold_in_the_own_shop_is_one_sale(says):
    game = Game()
    _short(game, seen(KUMBI, WHOLE, **holds(700)), seen(KUMBI, WHOLE, **holds(650)), times=5)
    _short(game, seen(KUMBI, WHOLE, **holds(700)), seen(KUMBI, WHOLE, **{**GONE, "per_bundle": says}))
    _close(game)
    assert [(s["each"], s["items"]) for s in game.store.sales(KUMBI)] == [(WHOLE, 1)]


def test_a_stack_put_up_again_with_fewer_stars_in_the_own_shop_is_no_sale():
    game = Game()
    _short(game, seen(KUMBI, WHOLE, **holds(700)), times=5)
    _short(game, seen(KUMBI, WHOLE, **holds(650)), times=5)
    _close(game)
    assert game.store.sales(KUMBI) == [] and [r["was"] for r in game.store.listings(KUMBI)] == [None, None]


def test_two_stacks_on_two_pages_of_the_own_shop_stay_two():
    """One with fewer stars is no stack that some were sold from."""
    game, others = Game(), [seen(f"Filler {n}", 5) for n in range(5)]
    for top, stars in ((True, 700), (False, 650)):
        for _ in range(2):
            game.show(shop([*others, seen(KUMBI, WHOLE, **holds(stars))], "Hero A", top=top), player="Hero A")
    _close(game)
    assert sorted(r["per_bundle"] for r in game.store.listings(KUMBI)) == [650, 700]


@SOLD_FORMS
def test_stacks_never_seen_in_one_picture_make_no_sale(says):
    """A sold stack on one page of the own shop, and one for sale on another: nothing tells whether they are two or one that was put up again."""
    visit = Visit("Hero A", "", None, None, None, NOW, NOW)
    for one in (sold(stars=says), stack(650)):
        visit.match(Counter([one]))
    now, before = visit.gathered(), Counter([stack(700), stack(650)])
    assert now.unsure == {(KUMBI, WHOLE)} and compare(before, now) == ([], {})
    assert [s.items for s in compare(before, Counter(now))[0]] == [1]  # it is only this that keeps the sale out


# What is stored already (criterion 4)

def old_records(path=":memory:"):
    """As the older LeafPeek stored it: the old price and a sale by the price of a single star."""
    store = Store(path)
    visited(store, "Seller A", NOW - 900, (KUMBI, 700_000, holds(700)))
    visited(store, "Seller A", NOW - 800, (KUMBI, 700_000, holds(500)), was={(KUMBI, 700_000): 1000.0})
    visited(store, "Seller A", NOW - 700, (KUMBI, 600_000, holds(500)), was={(KUMBI, 600_000): 1400.0})
    visited(store, "Seller B", NOW - 600, (KUMBI, 700_000, {**GONE, "per_bundle": 700}), own=True)
    visited(store, "Seller C", NOW - 500, (KUMBI, 800_000, holds(700)))
    with store._db:
        store._db.executemany("insert into sales values (?, ?, ?, 'Use', ?, ?, ?)", [
            (4, KUMBI, STARS["id"], 1000.0, 700, NOW - 600),  # a stack that was sold
            (5, KUMBI, STARS["id"], 800_000 / 700, 50, NOW - 500)])  # one that only had 50 stars fewer
    return store


def test_what_was_recorded_by_the_star_counts_by_the_stack():
    store = old_records()
    assert [(r["each"], r["was"]) for r in store.listings(KUMBI)] == [(800_000, None), (700_000, None), (600_000, 700_000), (700_000, None), (700_000, None)]
    assert [(s["each"], s["items"], s["seller"]) for s in store.sales(KUMBI)] == [(700_000, 1, "Seller B")]
    assert {one["each"] for one in store.sold(KUMBI)} == {700_000}
    last = prices.own_last(store, KUMBI)
    assert (last.low, last.high) == (700_000, 700_000)


@pytest.mark.parametrize("column, first, between", [("server", "One", "Two"), ("finished", 1, 0)])
def test_the_old_price_is_of_the_last_finished_visit_on_the_same_server(column, first, between):
    store = Store(":memory:")
    for when, price, was in ((900, 700_000, None), (800, 500_000, None), (700, 600_000, {(KUMBI, 600_000): 1000.0})):
        visited(store, "Seller A", NOW - when, (KUMBI, price, holds(700)), was=was)
    with store._db:
        store._db.executemany(f"update visits set {column} = ? where id = ?", [(first, 1), (between, 2), (first, 3)])
    assert [(r["each"], r["was"]) for r in store.listings(KUMBI)][0] == (600_000, 700_000)


@pytest.mark.parametrize("held", [(700, 500), (700, 1)])
def test_two_old_sales_at_one_price_are_two_stacks(held):
    """An older LeafPeek stored one for each number of stars, by the price of a single star."""
    store = Store(":memory:")
    visited(store, "Seller A", NOW, *((KUMBI, 700_000, {**GONE, "per_bundle": stars}) for stars in held))
    with store._db:
        store._db.executemany("insert into sales values (1, ?, ?, 'Use', ?, ?, ?)", [(KUMBI, STARS["id"], 700_000 / stars, stars, NOW) for stars in held])
    assert [(s["each"], s["items"]) for s in store.sales(KUMBI)] == [(700_000, 1)] * 2


def test_market_values_are_of_whole_stacks_of_any_size():
    store = Store(":memory:")
    for seller, price, given in (("Seller A", 600_000, holds(700)), ("Seller B", 700_000, holds(64)), ("Seller C", 800_000, holds(1)),
                                 ("Seller D", 710_000, GONE), ("Seller E", 720_000, GONE), ("Seller F", 730_000, {**GONE, "per_bundle": 500})):
        visited(store, seller, NOW - 100, (KUMBI, price, given))
    found = prices.values(store, KUMBI, NOW)
    assert (found.sold.price, found.listed.price) == (720_000, 700_000)
    assert prices.item(store, KUMBI, NOW)["summary"]["seen_sold"] == 3


def test_reading_older_records_changes_nothing_stored(tmp_path):
    path = tmp_path / "scans.sqlite3"
    old_records(path).close()
    before = path.read_bytes()
    store = Store.read_only(path)
    assert store.listings(KUMBI)[0]["each"] == 800_000 and len(store.sales(KUMBI)) == 1
    prices.item(store, KUMBI, NOW)
    store.close()
    assert path.read_bytes() == before


def test_a_new_record_keeps_the_number_of_stars_for_an_older_leafpeek():
    store = Store(":memory:")
    visited(store, "Seller A", NOW, (KUMBI, WHOLE, holds(700)))
    assert store._db.execute("select price, per_bundle, count from listings").fetchall() == [(WHOLE, 700, 700)]


# What the player reads (criterion 5)

def test_the_words_beside_a_stack_have_no_each():
    game = game_with(seen(KUMBI, 700_000, **holds(64)), prices_of=())
    for n, price in enumerate((700_000, 730_000, 800_000)):
        visited(game.store, f"Shop {n}", NOW - 100, (KUMBI, price, GONE))
    said = told(drawn_at(game, seen(KUMBI, 644_444, **holds(700)), seen("Arrow for Bow", 644_444, per_bundle=700, id=2_060_000)))
    assert said == ["-12%", "644K, market sold 730K", "yours 700,000", "-", "921 each, market -"]


def test_the_page_tells_a_stack_s_whole_price_and_how_many_it_holds():
    page, store, _ = shown()
    visited(store, "Seller S", NOW - 1, (KUMBI, 644_444, holds(700)))
    newest = next(t for t in of("table", drawn(page)) if t.get("id") == "newest")
    assert newest["rows"][0]["cells"][1:3] == [{"price": 644_444, "note": "a stack of 700"}, {"number": 1, "unit": "stack of 700"}]
    page.search(KUMBI)
    parts = drawn(page)
    listed = next(t for t in of("table", parts) if t["columns"][0] == "Seller" and t.get("id") != "newest")
    assert listed["columns"][1] == "Price of a stack" and listed["rows"][0]["cells"][1] == {"price": 644_444}
    assert "The last 7 days, every shop's prices, for a stack" in [t.get("title") for t in of("table", parts)]
    assert [c["title"] for c in of("chart", parts)] == ["Price of a stack, last 7 days"]


@pytest.mark.parametrize("says, note", [(1, "a whole stack"), (700, "a stack of 700")])
def test_the_newest_listings_tell_a_sold_stack_as_one_and_as_sold(says, note):
    page, store, _ = shown()
    visited(store, "Seller S", NOW - 1, (KUMBI, WHOLE, {**GONE, "per_bundle": says}))
    newest = next(t for t in of("table", drawn(page)) if t.get("id") == "newest")
    assert newest["rows"][0]["cells"][1:3] == [{"price": WHOLE, "note": note}, {"text": "SOLD", "tone": "info", "chip": True}]


def test_a_table_of_several_items_says_each_or_stack_only_with_stars_in_it():
    opal, stars = ("Opal", 800, {}), (KUMBI, WHOLE, holds(700))

    def titles(*rows):
        page, store, _ = shown()
        visited(store, "Seller S", NOW - 1, *rows)
        card = page.card(open_shop(*(on_sale(name, price, **given) for name, price, given in rows)), (), -10, 10)
        newest = next(t for t in of("table", drawn(page)) if t.get("id") == "newest")
        return newest["columns"][1], card[1].message()["columns"][2]

    assert titles(opal) == ("Price, each", "Price, each")
    assert titles(opal, stars) == ("Price, each or stack", "Price, each or stack")


def test_the_open_shop_says_that_stars_are_priced_by_the_stack():
    page, _, _ = shown()
    table, lines = shop_of(drawn(page, (), -10, 10, open_shop(on_sale(KUMBI, 644_444, 800_000, **holds(700)))))
    assert table["rows"][0]["cells"][1]["text"] == "-19%" and table["rows"][0]["cells"][2] == {"price": 644_444, "note": "a stack of 700"}
    assert lines[0].startswith("Prices are for one item, and for throwing stars for a whole stack. Market value: ")
    _, lines = shop_of(drawn(page, (), -10, 10, open_shop(on_sale(KUMBI, 5, why="unread", **holds(700)), {**on_sale("Blue Avenger", 5), "check": None}, seller=None)))
    assert lines[-1].endswith("names those stats.") and len(lines[-1]) < VERDICT  # the longest there is, and not cut
