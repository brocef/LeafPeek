"""The Market Analyzer's web page as UI parts (work item 2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-
and-listings). Every seller, title and price here is invented, never a real player's."""

from __future__ import annotations

from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row, Sale, Visit

DAY = prices.DAY
NOW = 10_000_000.0


def visited(store, seller, when, *rows, title="Made-up wares", sales=(), own=None, channel=4, map="Free Market <1>", was=None):
    """One shop seen once. A row is (name, price) with more of `Row`'s fields after them."""
    made = Counter()
    for name, price, *more in rows:
        given = {"id": None, "category": "Etc", "per_bundle": 1, "count": 1, "sold": False, **(more[0] if more else {})}
        made[Row(name, given["id"], given["category"], price, given["per_bundle"], given["count"], given["sold"])] += 1
    visit = Visit(seller, title, None, channel, map, when, when, made)
    visit.player = None if own is None else seller if own else "Somebody Else"
    store.write(visit, True, [Sale(name, None, "Etc", each, items) for name, each, items in sales], was or {})


# What the page needs from the store (plan step 3)

def _some_items(store):
    visited(store, "Seller A", NOW - 9 * DAY, ("Ruby", 5), ("Opal", 700))
    visited(store, "Seller B", NOW - 100, ("Opal", 800, {"id": 7, "category": ""}), ("Topaz", 60, {"category": "Etc"}))
    visited(store, "Seller C", NOW - 50, ("Opal", 900, {"id": 7}), ("Opal", 900, {"id": 7}), ("Garnet", 10, {"id": 1}), ("Garnet", 11, {"id": 2}))


ITEMS = [{"name": "Opal", "id": 7, "category": "Etc", "seen": NOW - 50, "listings": 3},  # the older visit's row is not in the week
         {"name": "Garnet", "id": None, "category": "Etc", "seen": NOW - 50, "listings": 2},  # two IDs under one name: neither is certain
         {"name": "Topaz", "id": None, "category": "Etc", "seen": NOW - 100, "listings": 1},
         {"name": "Ruby", "id": None, "category": "Etc", "seen": NOW - 9 * DAY, "listings": 0}]


def test_every_item_comes_with_its_id_category_last_sight_and_listings_since_most_listed_first():
    store = Store(":memory:")
    assert store.items(0) == [] and store.last_seen() is None and store.listing_count() == 0
    _some_items(store)
    assert store.items(NOW - 7 * DAY) == ITEMS
    assert store.items(0)[0]["listings"] == 4
    assert store.last_seen() == NOW - 50 and store.listing_count() == 7  # not 8: two alike rows of one shop are one record


def test_items_listed_alike_stand_by_when_they_were_seen_and_then_by_name():
    store = Store(":memory:")
    visited(store, "Seller A", NOW - 10, ("B", 1), ("A", 1))
    visited(store, "Seller B", NOW - 5, ("C", 1))
    assert [i["name"] for i in store.items(0)] == ["C", "A", "B"]


def test_listings_can_begin_further_on():
    store = Store(":memory:")
    for n in range(5):
        visited(store, f"Seller {n}", NOW - n, ("Opal", 100 + n))
    every = store.listings()
    assert store.listings(newest=2, offset=2) == every[2:4] and store.listings(newest=9, offset=4) == every[4:]
    assert store.listings(newest=2, offset=5) == [] and store.listings(newest=2) == every[:2]


def test_a_store_opened_for_reading_only_gives_them_too(tmp_path):
    store = Store(tmp_path / "scans.sqlite3")
    _some_items(store)
    store.close()
    reading = Store.read_only(tmp_path / "scans.sqlite3")
    try:
        assert reading.items(NOW - 7 * DAY) == ITEMS and reading.last_seen() == NOW - 50 and reading.listing_count() == 7
        assert len(reading.listings(newest=2, offset=1)) == 2
    finally:
        reading.close()


def test_the_middle_price_of_each_day_oldest_first_without_sold_rows_and_jokes():
    store = Store(":memory:")
    visited(store, "Seller A", NOW - 6.5 * DAY, ("Opal", 100), ("Opal", 300))  # 200
    visited(store, "Seller B", NOW - 2.5 * DAY, ("Opal", 500), ("Opal", 510), ("Opal", 99_000))  # the joke is left out: 505
    visited(store, "Seller C", NOW - 2.2 * DAY, ("Opal", 9, {"sold": True}))
    visited(store, "Seller D", NOW - 60, ("Opal", 6000, {"per_bundle": 10}))  # 600 each
    assert prices.days(store.listings("Opal", NOW - prices.WEEK), NOW) == [200, 505, 600]
    assert prices.days([], NOW) == []


def test_a_listing_exactly_a_week_old_or_later_than_now_counts_in_the_first_or_the_last_day():
    """The clock can be set back; then a listing's time is after now."""
    store = Store(":memory:")
    for when, price in ((NOW - prices.WEEK, 100), (NOW - 6.9 * DAY, 300), (NOW - 5, 700), (NOW + 3 * DAY, 900)):
        visited(store, f"Seller {price}", when, ("Opal", price))
    assert prices.days(store.listings("Opal", NOW - prices.WEEK), NOW) == [200, 800]


def test_the_lowest_price_now_is_of_each_shop_s_newest_visit():
    store = Store(":memory:")
    visited(store, "Seller A", NOW - 3 * DAY, ("Opal", 100))
    visited(store, "Seller A", NOW - DAY, ("Opal", 500))  # the same shop asks more now
    visited(store, "Seller B", NOW - 2 * DAY, ("Opal", 400), ("Opal", 5, {"sold": True}))
    listings = store.listings("Opal", NOW - prices.WEEK)
    assert prices.lowest_now(listings) == 400 == prices.item(store, "Opal", NOW)["summary"]["lowest_listed"]
    assert prices.lowest_now([]) is None
