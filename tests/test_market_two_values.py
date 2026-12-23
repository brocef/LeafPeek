"""An item's two market values: "sold", what buyers paid, and "listed", what shops ask (work item
2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one; the criteria are its spec's).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import pytest

from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.prices import MarketValue
from leafpeek.plugins.market_analyzer.store import Store
from test_market_page import visited

DAY = prices.DAY
NOW = 10_000_000.0


def for_sale(each, count=1, per_bundle=1, name="Opal"):
    return name, each * per_bundle, {"count": count, "per_bundle": per_bundle}


def gone(each, per_bundle=1, name="Opal"):
    """A sold row."""
    return name, each * per_bundle, {"count": 0, "per_bundle": per_bundle, "sold": True}


def noticed(each, items=1, name="Opal"):
    return name, each, items


def store_of(*visits):
    """A store with these visits: (seller, when, its rows, the sales noticed in it)."""
    store = Store(":memory:")
    for seller, when, rows, *sales in visits:
        visited(store, seller, when, *rows, sales=sales[0] if sales else ())
    return store


def values(store, now=NOW, **given):
    """The two values as (price, how it was found), None for one that is not known."""
    return tuple(one and (one.price, one.how) for one in prices.values(store, "Opal", now, **given))


# How the values are made (criteria 1 and 2)

def test_the_same_sale_seen_again_makes_no_sold_value_and_a_third_shop_does():
    """Criterion 1."""
    store = store_of(("Shop A", NOW - 90, [gone(800)]), ("Shop A", NOW - 80, [gone(800)]), ("Shop A", NOW - 70, [gone(800)] * 4), ("Shop B", NOW - 60, [gone(900)]))
    assert values(store) == (None, None)
    visited(store, "Shop B", NOW - 50, gone(900), sales=[noticed(900)])
    assert values(store) == (None, None)
    visited(store, "Shop C", NOW - 40, sales=[noticed(1000)])
    assert values(store) == ((900, "sold in 3 shops"), None)


def three_sold(*more):
    return store_of(*((f"Shop {letter}", NOW - 100, [gone(each)]) for letter, each in zip("ABC", (800, 900, 1000))), *more)


def test_a_joke_a_week_and_several_prices_of_one_shop():
    """Criterion 2."""
    store = three_sold(("Shop D", NOW - 90, [gone(90_000)]))
    assert values(store) == ((900, "sold in 4 shops"), None) and values(store, NOW + 8 * DAY) == (None, None)
    visited(store, "Shop A", NOW - 80, gone(800))
    visited(store, "Shop A", NOW - 70, gone(1200))  # now at 800, twice, and 1,200: its price is 1,000
    assert values(store) == ((1000, "sold in 4 shops"), None)
    assert values(three_sold(), leave_out="Shop B") == (None, None) and values(three_sold(), leave_out="Shop X")[0] == (900, "sold in 3 shops")


def test_neither_value_takes_the_other_s_prices():
    """Criterion 2, and a noticed sale of a shop that has the item for sale."""
    assert values(three_sold(("Shop D", NOW - 50, [for_sale(5000)]))) == ((900, "sold in 3 shops"), None)
    store = store_of(*((f"Shop {letter}", NOW - 100, [for_sale(each)]) for letter, each in zip("ABC", (500, 600, 700))))
    assert values(store) == (None, (600, "listed by 3 shops"))
    visited(store, "Shop D", NOW - 50, gone(10))
    assert values(store) == (None, (600, "listed by 3 shops"))
    assert values(store, leave_out="Shop A") == (None, None)  # two shops are too few


def asked(*prices_asked, days_ago=2):
    return [(f"Shop {letter}", NOW - days_ago * DAY, [for_sale(each)]) for letter, each in zip("ABCDEFGH", prices_asked)]


def test_a_shop_that_sold_out_no_longer_counts_with_its_older_price():
    """Criterion 2: in the listed value, the lowest and highest prices now, who lists it now, and the price of a clean piece."""
    store = store_of(*asked(500, 900, 1000, 1100))

    def now():
        found = prices.item(store, "Opal", NOW)
        return (values(store)[1], prices.lowest_now(store.listings("Opal", NOW - prices.WEEK)), found["summary"]["lowest_listed"],
                [one["seller"] for one in found["listings"]], prices.low(store, "Opal", NOW).price)

    assert now() == ((950, "listed by 4 shops"), 500, 500, ["Shop A", "Shop B", "Shop C", "Shop D"], 500)
    visited(store, "Shop A", NOW - DAY, gone(500))
    assert now() == ((1000, "listed by 3 shops"), 900, 900, ["Shop B", "Shop C", "Shop D"], 900)
    visited(store, "Shop D", NOW - DAY, ("Garnet", 5))  # a visit that did not have the item says nothing of it
    assert now()[0] == (1000, "listed by 3 shops")


def test_a_shop_that_sold_one_and_asks_more_for_the_next_counts_with_what_it_asks():
    """Criterion 2."""
    store = store_of(*asked(1100, 1200, 1300))
    visited(store, "Shop B", NOW - DAY, gone(1000), for_sale(1290), for_sale(1250))  # its lowest counts
    assert values(store) == (None, (1250, "listed by 3 shops"))


@pytest.mark.parametrize("days", [1, 7, 30])
def test_the_look_back_holds_for_both_values_to_its_last_second(days):
    rows = [gone(800), for_sale(900)]
    at_the_edge = store_of(*((f"Shop {n}", NOW - days * DAY, rows) for n in range(3)))
    assert values(at_the_edge, days=days) == ((800, "sold in 3 shops"), (900, "listed by 3 shops"))
    assert values(at_the_edge, NOW + 1, days=days) == (None, None)
    assert values(at_the_edge) == (values(at_the_edge, days=days) if days <= 7 else (None, None))  # 7 days unless told


def test_a_sold_value_knows_when_the_newest_of_its_sales_was_seen():
    store = store_of(("Shop A", NOW - 6 * DAY, [gone(800)]), ("Shop B", NOW - 5 * DAY, [gone(800)]), ("Shop C", NOW - 4 * DAY, [gone(800), for_sale(900)]),
                     ("Shop D", NOW - DAY, [for_sale(900)]))
    assert prices.values(store, "Opal", NOW).sold == MarketValue(800, "sold in 3 shops", "sold", NOW - 4 * DAY)
    visited(store, "Shop D", NOW - 3 * DAY, sales=[noticed(800)])
    assert prices.values(store, "Opal", NOW).sold.seen == NOW - 3 * DAY
    assert prices.values(store, "Opal", NOW, leave_out="Shop D").sold.seen == NOW - 4 * DAY


# What LeafPeek saw sold and listed, each shop's price once (criterion 8's counts)

def counted(store, which="sold"):
    """{(seller, price for one): how many}, and the times first seen."""
    listings, sales = store.listings("Opal"), store.sales("Opal")
    found = prices.seen_sold(listings, sales) if which == "sold" else prices.seen_listed(listings)
    return {key: count for key, (_, count) in found.items()}, {key: first for key, (first, _) in found.items()}


def test_a_stack_that_falls_twice_and_sells_out_is_seen_sold_once_twice_and_three_times():
    store, seen = store_of(("Shop A", NOW - 400, [for_sale(5, count=10)])), []
    for n, (rows, items) in enumerate((([for_sale(5, count=6)], 4), ([for_sale(5, count=2)], 4), ([gone(5)], 2))):
        visited(store, "Shop A", NOW - 300 + n * 100, *rows, sales=[noticed(5, items)])
        seen.append(counted(store)[0])
    assert seen == [{("Shop A", 5): 1}, {("Shop A", 5): 2}, {("Shop A", 5): 3}]
    assert counted(store)[1] == {("Shop A", 5): NOW - 300}


def test_a_sold_bundle_is_one_however_many_pieces_went():
    store = store_of(("Shop A", NOW - 100, [gone(5, per_bundle=200)], [noticed(5, 200)]))
    assert counted(store)[0] == {("Shop A", 5): 1}


@pytest.mark.parametrize("sales_noticed, times", [((), 1), ((noticed(5),), 2)])
def test_a_row_listed_again_at_the_same_price_and_sold_again(sales_noticed, times):
    store = store_of(("Shop A", NOW - 400, [gone(5)], sales_noticed), ("Shop A", NOW - 300, [for_sale(5)]), ("Shop A", NOW - 200, [gone(5)], sales_noticed))
    assert counted(store)[0] == {("Shop A", 5): times}


def test_the_most_sold_rows_of_one_visit_count_for_each_shop_and_price():
    store = store_of(("Shop A", NOW - 400, [gone(5)] * 3 + [gone(6)]), ("Shop A", NOW - 300, [gone(5)] * 2), ("Shop B", NOW - 200, [gone(5), gone(5, per_bundle=10)]))
    assert counted(store) == ({("Shop A", 5): 3, ("Shop A", 6): 1, ("Shop B", 5): 2}, {("Shop A", 5): NOW - 400, ("Shop A", 6): NOW - 400, ("Shop B", 5): NOW - 200})


def test_a_row_for_sale_is_seen_listed_once_however_many_visits_saw_it():
    store = store_of(*(("Shop A", NOW - 400 + n, [for_sale(5)]) for n in range(3)), ("Shop A", NOW - 100, [for_sale(5), for_sale(5), for_sale(7), gone(9)]))
    assert counted(store, "listed") == ({("Shop A", 5): 2, ("Shop A", 7): 1}, {("Shop A", 5): NOW - 400, ("Shop A", 7): NOW - 100})


# The two choices the owner can still make otherwise (spec section 4)

SOLD, LISTED = MarketValue(1190, "sold in 3 shops", "sold", NOW), MarketValue(1300, "listed by 3 shops")


def test_the_lean_shows_and_compares_with_the_sold_value_or_else_the_listed_one():
    for choice in (prices.shown, prices.against):
        assert [choice(*both) for both in ((SOLD, LISTED), (None, LISTED), (SOLD, None), (None, None))] == [SOLD, LISTED, SOLD, None]
