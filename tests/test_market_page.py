"""The Market Analyzer's web page as UI parts (work item 2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-
and-listings). Every seller, title and price here is invented, never a real player's."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from leafpeek.host import ui_parts as checks
from leafpeek.host.plugins import Drawing
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugin import Text, actions_of, shape_message
from leafpeek.plugins.market_analyzer import main, prices
from leafpeek.plugins.market_analyzer import page as paging
from leafpeek.plugins.market_analyzer.checks import Check
from leafpeek.plugins.market_analyzer.page import ITEMS as ON_A_PAGE
from leafpeek.plugins.market_analyzer.page import KEPT, LINES, NEWEST, OPENING, RETRY, Page
from leafpeek.plugins.market_analyzer.sold import Seen, sales
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import WRITE_EVERY, Row, Sale, Visit
from leafpeek.tables import items
from test_market_analyzer import CHOICES, Game, choose, row, shop
from test_market_checks import END, ME, TOP, WHOLE, Shop, letters, numbers, pointed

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


EVERY = [{"name": "Opal", "id": 7, "category": "Etc", "seen": NOW - 50, "listings": 3},  # the older visit's row is not in the week
         {"name": "Garnet", "id": None, "category": "Etc", "seen": NOW - 50, "listings": 2},  # two IDs under one name: neither is certain
         {"name": "Topaz", "id": None, "category": "Etc", "seen": NOW - 100, "listings": 1},
         {"name": "Ruby", "id": None, "category": "Etc", "seen": NOW - 9 * DAY, "listings": 0}]


def test_every_item_comes_with_its_id_category_last_sight_and_listings_since_most_listed_first():
    store = Store(":memory:")
    assert store.items(0) == [] and store.last_seen() is None and store.listing_count() == 0
    _some_items(store)
    assert store.items(NOW - 7 * DAY) == EVERY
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
        assert reading.items(NOW - 7 * DAY) == EVERY and reading.last_seen() == NOW - 50 and reading.listing_count() == 7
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


# The page (plan step 4)

class Clock:
    def __init__(self, now=NOW):
        self.now = now

    def __call__(self):
        return self.now


def of(kind, parts):
    """The messages of the parts of a kind, those in sections too."""
    found = []
    for part in parts:
        found += [part] * (part["type"] == kind) + of(kind, part.get("parts", []))
    return found


def drawn(page, *given):
    """The page's parts as they are sent, which the host takes whole."""
    parts = [part.message() for part in page.parts(*given)]
    Drawing.of({"type": "draw", "shapes": [], "panel": [], "web_panel": parts, "data": None})
    return parts


def click(page, id):
    actions_of(page.parts())["click"][id]()


def items_of(parts):
    """The item list's table."""
    return next(t for t in of("table", parts) if t.get("id") == "items")


def names(table):
    return [r["cells"][0]["text"] for r in table["rows"]]


def figures(parts):
    """An item in full, its one-row table: {column: cell}."""
    table = next(t for t in of("table", parts) if "Average sold" in t["columns"])
    return dict(zip(table["columns"], table["rows"][0]["cells"]))


def three_shops(store):
    """Criterion 5's store: Opal in 3 shops, and other names with an o."""
    visited(store, "Seller A", NOW - 3 * DAY, ("Opal", 1000), ("Topaz", 50), ("Stone Golem Hat", 5_000_000, {"category": "Equip", "id": 9}))
    visited(store, "Seller B", NOW - 2 * DAY, ("Opal", 1200), title="Gems, cheap", map="Free Market <7>", channel=None)
    visited(store, "Seller C", NOW - 3600, ("Opal", 9000, {"per_bundle": 10, "count": 4, "id": 7}), ("Opal", 1100, {"sold": True, "count": 0}), ("Meat", 4582, {"per_bundle": 100}),
            sales=[("Opal", 1100, 1)], was={("Opal", 900.0): 950.0})
    visited(store, "Hero A", NOW - 3 * DAY, ("Garnet", 60), own=True)


def shown():
    store, clock = Store(":memory:"), Clock()
    three_shops(store)
    return Page(store, clock), store, clock


def test_the_page_s_parts_stand_in_their_order():
    page, _, _ = shown()
    parts = drawn(page)
    assert [p["type"] for p in parts] == ["input", "pairs", "section", "section", "section"]
    assert parts[0] == {"type": "input", "id": "search", "button": "Search", "placeholder": "Search an item, for example Meat", "value": ""}
    assert [p["title"] for p in parts[2:]] == ["Shop open now", "Items recorded", "Newest listings"]
    assert parts[1]["pairs"] == [{"label": "Last shop recorded", "value": {"time": NOW - 3600, "time_form": "age"}},
                                 {"label": "Recorded so far", "value": "4 shop visits, 8 listings"}]


def test_each_problem_the_panel_says_is_on_the_page():
    page, _, _ = shown()
    assert drawn(page, ("no disk", "x" * 900))[1]["pairs"][2:] == [
        {"label": "Problem", "value": {"text": "no disk", "tone": "bad"}}, {"label": "Problem", "value": {"text": "x" * 299 + "…", "tone": "bad"}}]
    assert len(drawn(page)[1]["pairs"]) == 2  # gone once the panel says none


def test_the_item_list_says_what_each_item_costs_and_when_it_was_seen():
    page, _, _ = shown()
    table = items_of(drawn(page))
    assert table["columns"] == ["Item", "Sold", "Listed", "Lowest now", "7 days", "Last seen"]
    assert (table["total"], table["offset"]) == (5, 0) and names(table) == ["Opal", "Meat", "Garnet", "Stone Golem Hat", "Topaz"]
    opal, meat, *_, topaz = [r["cells"] for r in table["rows"]]
    assert opal[:4] == [{"text": "Opal", "item": 7, "note": "Etc"}, {"text": "–", "note": "seen sold once"}, {"price": 1000, "note": "seen listed 3 times"}, {"price": 900}]
    assert opal[4:] == [{"text": "The middle price of each day", "spark": [1000, 1200, 900], "note": "↓ 10%"}, {"time": NOW - 3600, "time_form": "age"}]  # neutral: up is not bad
    assert meat[1:5] == [{"text": "–", "note": "not seen sold"}, {"text": "–", "note": "seen listed once"}, {"number": 45.82, "decimals": 2}, {"text": "–"}]
    assert topaz[0]["item"] == "Topaz"  # no ID recorded: by its name


DEPENDS = {"text": "–", "note": "depends on its stats"}


def test_equipment_has_no_market_value():
    """Its prices would mix clean and scrolled pieces. Its other figures and its chart are there."""
    page, store, _ = shown()
    for n in range(3):
        visited(store, f"Shop {n}", NOW - 60, ("Stone Golem Hat", 4_000_000 + n, {"category": "Equip"}), ("Stone Golem Hat", 3_000_000, {"category": "Equip", "sold": True}))
    hat = next(r["cells"] for r in items_of(drawn(page))["rows"] if r["cells"][0]["text"] == "Stone Golem Hat")
    assert hat[1:4] == [DEPENDS, DEPENDS, {"price": 4_000_000}]
    page.search("Stone Golem Hat")
    parts = drawn(page)
    cells = figures(parts)
    assert cells["Sold"] == cells["Listed"] == DEPENDS and (cells["Seen sold"], cells["Seen listed"]) == ({"number": 3}, {"number": 4})
    assert cells["Average sold"] == {"price": 3_000_000} and cells["Highest now"] == {"price": 5_000_000}
    (chart,) = of("chart", parts)
    assert len(chart["series"][1]["points"]) == 3 and [r["name"].split()[0] for r in chart["references"]] == ["Highest", "Lowest"]


@pytest.mark.parametrize("category", [None, "", "Etc"])
def test_what_needs_a_hover_has_no_market_value_whatever_category_was_recorded(category):
    """Hero's Gladius is equipment, or an Etc item, so the reader gives it no category."""
    page, store, _ = shown()
    for n in range(3):
        visited(store, f"Shop {n}", NOW - 60, ("Hero's Gladius", 1000 + 400 * n, {"category": category}), ("Hero's Gladius", 900, {"category": category, "sold": True}))
    line = next(r["cells"] for r in items_of(drawn(page))["rows"] if r["cells"][0]["text"] == "Hero's Gladius")
    assert line[1:4] == [DEPENDS, DEPENDS, {"price": 1000}]
    page.search("Hero's Gladius")
    parts = drawn(page)
    cells = figures(parts)
    assert cells["Sold"] == cells["Listed"] == DEPENDS and "mix clean and scrolled" in json.dumps(of("row", parts))
    (table,) = [t for t in of("table", parts) if t["columns"][0] == "Seller"]
    assert table["columns"][3] == "Against market" and [r["cells"][3] for r in table["rows"]] == ["–"] * 3


def test_alike_sold_pieces_of_equipment_each_count():
    page, store, _ = shown()
    visited(store, "Seller D", NOW - 60, *[("Blue Avenger", 900, {"category": "Equip", "sold": True})] * 3)
    page.search("Blue Avenger")
    parts = drawn(page)
    (table,) = [t for t in of("table", parts) if t["columns"][-1] == "Sold"]
    assert figures(parts)["Seen sold"] == {"number": 3} and [r["cells"][1]["note"] for r in table["rows"]] == ["3 rows"]


def test_the_percent_of_who_lists_an_item_is_rounded_as_on_the_game():
    page, store, _ = shown()
    visited(store, "Seller D", NOW - 60, ("Opal", 1025), ("Opal", 975))
    for n in range(4):
        visited(store, f"Buyer {n}", NOW - 60, ("Opal", 1000, {"sold": True}))
    page.search("Opal")
    (table,) = [t for t in of("table", drawn(page)) if t["columns"][0] == "Seller"]
    assert {r["cells"][1]["price"]: r["cells"][2]["text"] for r in table["rows"]} == {900: "-10%", 975: "-3%", 1000: "0%", 1025: "+3%", 1200: "+20%"}


def test_a_search_for_a_whole_name_gives_the_item_in_full():
    """Criterion 5: the figures are `prices.item`'s, and its listings stand cheapest first."""
    page, store, _ = shown()
    page.search("  opal ")
    parts = drawn(page)
    found = prices.item(store, "Opal", NOW)
    summary, cells = found["summary"], figures(parts)
    assert parts[0]["value"] == "opal" and parts[3]["title"] == "Opal"
    assert cells["Item"] == {"text": "Opal", "item": 7, "note": "Etc"}
    assert list(cells) == ["Item", "Sold", "Listed", "Your last price", "Lowest now", "Highest now", "Average sold", "Average listed", "Seen sold", "Seen listed"]
    assert cells["Listed"] == {"price": summary["listed"].price, "note": "listed by 3 shops"} == {"price": 1000, "note": "listed by 3 shops"}
    assert summary["sold"] is None and cells["Sold"] == {"text": "–", "note": "too few prices yet"}
    assert (cells["Lowest now"], cells["Highest now"]) == ({"price": 900}, {"price": 1200})
    assert cells["Average listed"]["price"] == summary["average_listed"] and cells["Average sold"] == {"price": 1100}
    assert (cells["Seen listed"], cells["Seen sold"]) == ({"number": summary["seen_listed"]}, {"number": summary["seen_sold"]}) == ({"number": 3}, {"number": 1})
    assert cells["Your last price"] == {"text": "–", "note": "not seen in your shop"}
    listings = next(t for t in of("table", parts) if t["columns"][0] == "Seller")
    assert listings["title"] == "Listed now, cheapest first" and listings["sort"] == {"column": 1}
    assert listings["columns"] == ["Seller", "Price, each", "Against listed", "In stock", "Where", "Seen"]
    assert [r["cells"] for r in listings["rows"]] == [
        [{"text": "Seller C", "note": "Made-up wares"}, {"price": 900, "note": "down from 950"}, {"text": "-10%", "tone": "good", "strength": 3, "mark": "down", "chip": True},
         {"number": 4, "unit": "× 10"}, "Ch 4 · Free Market <1>", {"time": NOW - 3600, "time_form": "age"}],
        [{"text": "Seller A", "note": "Made-up wares"}, {"price": 1000}, {"text": "0%", "chip": True}, {"number": 1}, "Ch 4 · Free Market <1>",
         {"time": NOW - 3 * DAY, "time_form": "age"}],
        [{"text": "Seller B", "note": "Gems, cheap"}, {"price": 1200}, {"text": "+20%", "tone": "bad", "strength": 3, "mark": "up", "chip": True}, {"number": 1},
         "Ch ? · Free Market <7>", {"time": NOW - 2 * DAY, "time_form": "age"}]]
    assert parts[3]["parts"][-1]["pieces"] == [{"button": "Show all items", "id": "all items"}]  # no other name has these words


def test_the_history_chart_has_listed_and_sold_and_three_lines():
    page, _, _ = shown()
    page.search("Opal")
    (chart,) = of("chart", drawn(page))
    assert [(s["name"], s["style"], s.get("tone"), s.get("mark")) for s in chart["series"]] == [("Listed", "dots", None, None), ("Sold", "dots", "info", "up")]
    assert chart["series"][0]["points"] == [[NOW - 3 * DAY, 1000], [NOW - 2 * DAY, 1200], [NOW - 3600, 900]] and chart["series"][1]["points"] == [[NOW - 3600, 1100]]
    assert [(r["name"], r["value"]) for r in chart["references"]] == [("Highest 1.20K", 1200), ("Listed 1.00K", 1000), ("Lowest 900", 900)]
    assert [(r["text"], r["seconds"]) for r in chart["ranges"]] == [("Week", 7 * DAY), ("3 days", 3 * DAY), ("24 h", DAY)]
    assert chart["end"] == NOW and chart["clip"] == {"low": 105, "high": 10_500} and chart["kind"] == "price"


def bought(store, name, *paid, when=NOW - 60, category="Etc"):
    """One sold row of the item at each price, each in a shop of its own."""
    for n, price in enumerate(paid):
        visited(store, f"Buyer {n}", when, (name, price, {"sold": True, "count": 0, "category": category}))


@pytest.mark.parametrize("ago, words", [(60, "today"), (0.99 * DAY, "today"), (DAY, "1 day ago"), (1.99 * DAY, "1 day ago"), (6 * DAY, "6 days ago")])
def test_an_item_with_both_values_says_what_each_rests_on(ago, words):
    """Criterion 8. The age is the newest sale's."""
    page, store, _ = shown()
    bought(store, "Topaz", 40, 50, 60, when=NOW - ago)
    for n, price in enumerate((60, 70, 80)):
        visited(store, f"Shop {n}", NOW - 60, ("Topaz", price))
    line = next(r["cells"] for r in items_of(drawn(page))["rows"] if r["cells"][0]["text"] == "Topaz")
    assert line[1:4] == [{"price": 50, "note": "seen sold 3 times"}, {"price": 65, "note": "seen listed 4 times"}, {"price": 50}]
    page.search("Topaz")
    parts = drawn(page)
    cells = figures(parts)
    assert cells["Sold"] == {"price": 50, "note": f"sold in 3 shops, last seen {words}"} and cells["Listed"] == {"price": 65, "note": "listed by 4 shops"}
    assert (cells["Average sold"], cells["Average listed"], cells["Seen sold"], cells["Seen listed"]) == ({"price": 50}, {"price": 65}, {"number": 3}, {"number": 4})
    (chart,) = of("chart", parts)
    assert chart["series"][1]["points"] == [[NOW - ago, price] for price in (40, 50, 60)]
    assert [(r["name"], r["value"]) for r in chart["references"]] == [("Highest 80", 80), ("Sold 50", 50), ("Listed 65", 65), ("Lowest 40", 40)]
    (table,) = [t for t in of("table", parts) if t["columns"][0] == "Seller"]
    assert table["columns"][2] == "Against sold" and [r["cells"][2]["text"] for r in table["rows"]] == ["0%", "+20%", "+40%", "+60%"]


def test_a_sold_row_seen_in_several_visits_is_one_point_where_it_was_first_seen_and_one_sale():
    page, store, _ = shown()
    for hours in (30, 20, 10):
        visited(store, "Seller D", NOW - hours * 3600, *[("Topaz", 40, {"sold": True})] * 2, ("Topaz", 90, {"sold": True}), ("Topaz", 70))
    page.search("Topaz")
    parts = drawn(page)
    cells = figures(parts)
    assert of("chart", parts)[0]["series"][1]["points"] == [[NOW - 30 * 3600, 40], [NOW - 30 * 3600, 90]]
    assert (cells["Average sold"], cells["Seen sold"], cells["Seen listed"], cells["Average listed"]) == ({"price": 65}, {"number": 3}, {"number": 2}, {"price": 60})


def test_a_shop_that_sold_out_no_longer_stands_among_those_that_list_it():
    page, store, _ = shown()
    visited(store, "Seller C", NOW - 60, ("Opal", 9000, {"per_bundle": 10, "count": 0, "sold": True}))
    page.search("Opal")
    parts = drawn(page)
    (table,) = [t for t in of("table", parts) if t["columns"][0] == "Seller"]
    assert [r["cells"][0]["text"] for r in table["rows"]] == ["Seller A", "Seller B"]
    assert figures(parts)["Lowest now"] == {"price": 1000} and figures(parts)["Listed"] == FEW and table["columns"][2] == "Against market"


def test_what_was_seen_sold_of_a_piece_that_needs_a_hover_is_what_the_table_below_lists():
    """Two rows alike sold one after the other, the first cleared in between, are two, which no single visit shows. A visit the week before is not counted."""
    shop = visits_of((1, "AbB"), (2, "AB"), (3, "Ab"))
    page = Page(shop.store, Clock(3 * DAY + 3600))
    page.search("Blue Avenger")
    parts = drawn(page)
    assert sum(rows for _, rows, _ in sold_on(shop, 3)) == 2 == figures(parts)["Seen sold"]["number"]
    assert of("chart", parts)[0]["series"][1]["points"] == [[DAY, 66_000]]


@pytest.mark.parametrize("name", ["Topaz", "Blue Avenger"])
def test_the_page_reads_an_item_s_records_once(monkeypatch, name):
    """Criterion 11: for a line of the list, and for an item in full."""
    page, store, _ = shown()
    visited(store, "Seller D", NOW - 60, (name, 40, {"sold": True}), (name, 70))
    asked = []
    for which in ("listings", "sales"):
        monkeypatch.setattr(store, which, lambda *given, real=getattr(store, which), which=which, **more: asked.append((which, *given[:1])) or real(*given, **more))
    line = {"name": name, "id": None, "category": "Etc", "seen": NOW - 60, "listings": 1}
    for read in (lambda: page._figures(line), lambda: page.item(name, -10, 10)):
        asked.clear()
        read()
        assert sorted(asked) == [("listings", name), ("sales", name)]


def test_a_search_for_a_part_of_names_gives_every_name_that_has_it():
    page, _, _ = shown()
    page.search("O")
    parts = drawn(page)
    assert parts[3]["title"] == "Items called “O”" and names(items_of(parts)) == ["Opal", "Stone Golem Hat", "Topaz"]
    click(page, "all items")
    assert drawn(page)[0]["value"] == "" and items_of(drawn(page))["total"] == 5


def test_words_that_fit_one_item_only_give_it_in_full_and_the_other_names_stand_below_an_exact_one():
    page, store, _ = shown()
    page.search("golem")
    assert drawn(page)[3]["title"] == "Stone Golem Hat"
    visited(store, "Seller D", NOW - 60, ("Black Opal", 77))
    page.search("Opal")
    parts = drawn(page)
    assert parts[3]["title"] == "Opal" and names(items_of(parts)) == ["Black Opal"] and items_of(parts)["title"] == "Other items with these words"


def test_a_search_takes_either_apostrophe():
    page, store, _ = shown()
    visited(store, "Seller D", NOW - 60, ("Rombot’s Memory Card", 300))
    page.search("rombot's memory card")
    assert drawn(page)[3]["title"] == "Rombot’s Memory Card"


def test_a_search_that_finds_nothing_says_so():
    page, _, _ = shown()
    page.search("zzz")
    parts = drawn(page)
    assert items_of(parts)["empty"] == "Nothing recorded is called “zzz”." and items_of(parts)["rows"] == [] and not of("chips", parts)


def test_a_search_looks_in_every_category_whichever_was_chosen():
    page, _, _ = shown()
    click(page, "kind Equip")
    assert names(items_of(drawn(page))) == ["Stone Golem Hat"]
    page.search("a")
    assert len(names(items_of(drawn(page)))) == 5 and of("chips", drawn(page))[0]["chosen"] == "kind all"


def test_the_categories_are_counted_and_choose_what_the_list_holds():
    page, _, _ = shown()
    (chips,) = of("chips", drawn(page))
    assert chips["choices"] == [{"id": "kind all", "text": "All", "count": 5}, {"id": "kind Equip", "text": "Equip", "count": 1}, {"id": "kind Etc", "text": "Etc", "count": 4}]


def test_equipment_says_that_its_prices_mix_and_marks_no_deal():
    page, store, _ = shown()
    for n, price in enumerate((3_000_000, 4_000_000, 9_000_000)):
        visited(store, f"Shop {n}", NOW - 60, ("Stone Golem Hat", price, {"category": "Equip"}))
    page.search("Stone Golem Hat")
    parts = drawn(page)
    assert "mix clean and scrolled" in json.dumps(of("row", parts))
    (table,) = [t for t in of("table", parts) if t["columns"][0] == "Seller"]
    assert table["columns"][2] == "Against market" and [r["cells"][2] for r in table["rows"]] == ["–"] * 4


def test_a_name_of_several_items_says_so():
    page, store, _ = shown()
    visited(store, "Seller D", NOW - 60, ("Leaf", 5))
    page.search("Leaf")
    (warning, _all) = of("row", drawn(page))
    assert warning["tone"] == "warning" and warning["pieces"][0]["text"].startswith("Several of the game's items have this name")


@pytest.mark.parametrize("rows, age, cell", [
    ([("Opal", 1050)], 60, {"price": 1050, "tone": "info", "note": "today"}),
    ([("Opal", 1050), ("Opal", 1200)], 3 * DAY, {"price_range": [1050, 1200], "tone": "info", "note": "3 d ago"}),
    ([("Opal", 45, {"per_bundle": 100})], 20 * DAY, {"number": 0.45, "decimals": 2, "tone": "info", "note": "20 d ago"}),
    ([("Opal", 45, {"per_bundle": 100}), ("Opal", 5)], 60, {"text": "0.45-5", "tone": "info", "note": "today"}),
    ([("Blue Avenger", 1050, {"category": "Equip"})], 60, {"text": "–", "note": "not for equipment"}),
    ([("Puffy Brown Hat", 1050, {"category": "Equip"})], 60, {"text": "–", "note": "not for equipment"})])  # cosmetic: the page's part of the price groups gives it one
def test_the_player_s_last_price(rows, age, cell):
    page, store, _ = shown()
    visited(store, "Hero A", NOW - age, *rows, own=True)
    page.search(rows[0][0])
    assert figures(drawn(page))["Your last price"] == cell


def _tables(parts):
    """Every table in some parts, those opened under a row too."""
    for part in parts:
        if part["type"] == "table":
            yield part
        yield from _tables(part.get("parts", []))
        for one in part.get("rows", []):
            yield from _tables(one.get("detail", []))


def test_the_player_s_own_listing_is_marked():
    page, _, _ = shown()
    page.search("Garnet")
    seller = next(t for t in of("table", drawn(page)) if t["columns"][0] == "Seller")["rows"][0]["cells"][0]
    assert seller == {"text": "Hero A", "note": "Made-up wares", "tone": "info", "unit": "your shop"}


@pytest.mark.parametrize("opened", ["searched", "item 1 Opal", "new ", "shop 1 Opal"])
def test_the_player_s_own_listing_has_a_percent_without_green_or_red_wherever_the_item_is_opened(opened):
    """Good and bad are the buyer's view; the other sellers' percents keep theirs."""
    page, store, _ = shown()
    visited(store, "Hero A", NOW - 60, ("Opal", 500), own=True)
    given = (), -10, 10, open_shop(*SIX_ROWS)
    if opened == "searched":
        page.search("Opal")
    else:
        clicks = actions_of(page.parts(*given))["click"]
        clicks[next(id for id in clicks if id.startswith(opened) and id.endswith("Opal"))]()
    [table] = [t for t in _tables(drawn(page, *given)) if "Against listed" in t["columns"]]
    cells = {r["cells"][0]["text"]: r["cells"][2] for r in table["rows"]}
    own = cells.pop("Hero A")
    assert own["text"].startswith("-") and own == {"text": own["text"], "chip": True}
    assert {c["tone"] for c in cells.values() if c["text"] != "0%"} == {"good", "bad"}


@pytest.mark.parametrize("percent, cell", [(None, "–"), (0, {"text": "0%", "chip": True}), (-9, {"text": "-9%", "chip": True, "tone": "good", "mark": "down", "strength": 1}),
                                           (-10, {"text": "-10%", "chip": True, "tone": "good", "mark": "down", "strength": 2}),
                                           (-20, {"text": "-20%", "chip": True, "tone": "good", "mark": "down", "strength": 3}),
                                           (4, {"text": "+4%", "chip": True, "tone": "bad", "mark": "up", "strength": 3})])
def test_a_deal_s_strength_goes_by_the_player_s_thresholds(percent, cell):
    found = paging.deal(percent, -20, 0)
    assert (found.message() if percent is not None else found) == cell


def test_the_newest_listings_go_back_to_the_first_in_pages():
    page, store, _ = shown()
    for n in range(2 * NEWEST - 5):
        visited(store, "Seller D", NOW - 1000 + n, (f"Thing {n}", 10 + n, {"count": 3}))
    table = lambda: next(t for t in of("table", drawn(page)) if t.get("id") == "newest")  # noqa: E731
    total = 2 * NEWEST - 5 + 8
    first = table()
    assert (first["total"], first["offset"], len(first["rows"])) == (total, 0, NEWEST) and names(first)[0] == f"Thing {2 * NEWEST - 6}"
    assert first["rows"][0]["cells"][1:3] == [{"price": 24}, {"number": 3}]
    seen = names(first)
    for offset in (NEWEST, 2 * NEWEST):
        page.newest_page(offset)
        seen += names(table())
    assert len(seen) == total and set(seen) >= {"Opal", "Garnet", "Topaz"}
    page.newest_page(2**53 - 1)  # past the end: the last page
    assert (table()["offset"], names(table())) == (2 * NEWEST, seen[2 * NEWEST:])


def test_an_item_in_many_shops_shows_the_cheapest_and_says_so():
    page, store, _ = shown()
    most = LINES[0][0]
    for n in range(most):
        visited(store, f"Shop {n}", NOW - 60, ("Topaz", 100 + n))
    page.search("Topaz")
    table = next(t for t in of("table", drawn(page)) if t["columns"][0] == "Seller")
    assert table["title"] == f"Listed now, the {most} cheapest" and [r["cells"][1]["price"] for r in table["rows"]] == [50, *range(100, 100 + most - 1)]


def test_a_sold_listing_says_so_and_a_bundle_its_price():
    page, _, _ = shown()
    newest = next(t for t in of("table", drawn(page)) if t.get("id") == "newest")
    assert [r["cells"][1:3] for r in newest["rows"][:3]] == [[{"price": 900, "note": "10 for 9,000"}, {"number": 4, "unit": "× 10"}],
                                                             [{"price": 1100}, {"text": "SOLD", "tone": "info", "chip": True}],
                                                             [{"number": 45.82, "decimals": 2, "note": "100 for 4,582"}, {"number": 1, "unit": "× 100"}]]


def test_the_item_list_has_pages_and_an_offset_past_the_end_shows_the_last():
    page, store, _ = shown()
    visited(store, "Seller D", NOW - 9, *[(f"Thing {n:02}", 5) for n in range(2 * ON_A_PAGE)])
    page.items_page(ON_A_PAGE)
    assert items_of(drawn(page))["offset"] == ON_A_PAGE and len(items_of(drawn(page))["rows"]) == ON_A_PAGE
    page.items_page(10**15)
    last = items_of(drawn(page))
    assert (last["total"], last["offset"], len(last["rows"])) == (2 * ON_A_PAGE + 5, 2 * ON_A_PAGE, 5)
    page.search("Thing")  # another list begins at its start
    assert items_of(drawn(page))["offset"] == 0


def test_with_nothing_recorded_each_table_says_what_will_come():
    page = Page(Store(":memory:"), Clock())
    parts = drawn(page)
    assert parts[1]["pairs"] == [{"label": "Last shop recorded", "value": "none yet"}, {"label": "Recorded so far", "value": "0 shop visits, 0 listings"}]
    assert [t["empty"] for t in of("table", parts)] == ["No player shop in sight. Open one in the game, and its rows show here with their market value.",
                                                        "Nothing recorded yet. LeafPeek records every player shop you open in the game.",
                                                        "The rows of every shop you open come here, newest first."]


# The shop open now (plan step 5). tests/test_market_row_values.py shows it shops through the plugin

def on_sale(name, price, bought=None, asked=None, why="few", **more):
    """A row of the open shop, as the plugin gives it to the page. `bought` and `asked` are its item's sold and its listed value, and `why` why one is missing."""
    given = {"id": None, "category": "Etc", "per_bundle": 1, "count": 1, "sold": False, **more}
    values = prices.Values(None if bought is None else prices.MarketValue(bought, "sold in 3 shops", "sold", NOW - 6.5 * DAY),
                           None if asked is None else prices.MarketValue(asked, "listed by 8 shops"))
    return {"row": Row(name, given["id"], given["category"], price, given["per_bundle"], given["count"], given["sold"]),
            "market": prices.shown(*values), "against": prices.against(*values), "sold": values.sold, "listed": values.listed, "why": why}


def open_shop(*rows, **given):
    return {"open": True, "why": None, "seller": "Larkmoor", "title": "Scrolls and bits", "own": False, "days": 7, "rows": list(rows), **given}


SIX_ROWS = [on_sale("Opal", 880, 1000, 1100, id=7), on_sale("Topaz", 60, None, 50), on_sale("Garnet", 60, 60, sold=True), on_sale("Stone Golem Hat", 5_000_000, why="stats", category="Equip", id=9),
            on_sale("Meat", 6200, per_bundle=100), None]


def shop_of(parts):
    """The section "Shop open now": its table, and the words of the lines under it."""
    section = parts[2]
    return section["parts"][0], [p["pieces"][0]["text"] for p in section["parts"][1:]]


IN_3, BY_8 = "sold in 3 shops, last seen 6 days ago", "listed by 8 shops"
FEW = {"text": "–", "note": "too few prices yet"}
BELOW = ("Prices are for one item. Market value: the last 7 days, without this shop's own prices. "
         "The percent compares with the sold value, or with the listed one where too few were seen sold.")


def test_the_open_shop_shows_each_kind_of_row():
    """Criterion 6."""
    page, _, _ = shown()
    parts = drawn(page, (), -10, 10, open_shop(*SIX_ROWS))
    table, lines = shop_of(parts)
    assert parts[2]["title"] == "Larkmoor's shop · Scrolls and bits" and "tone" not in parts[2]
    assert table["columns"] == ["Item", "Deal", "Recorded", "Market value"]
    assert [r["cells"] for r in table["rows"]] == [
        [{"text": "Opal", "item": 7}, {"text": "-12%", "tone": "good", "strength": 3, "mark": "down", "chip": True}, {"price": 880},
         {"price": 1000, "note": IN_3}],
        [{"text": "Topaz", "item": "Topaz"}, {"text": "+20%", "tone": "bad", "strength": 3, "mark": "up", "chip": True}, {"price": 60}, {"price": 50, "note": BY_8}],
        [{"text": "Garnet", "item": "Garnet"}, {"text": "SOLD", "tone": "info", "chip": True}, {"price": 60}, {"price": 60, "note": IN_3}],
        [{"text": "Stone Golem Hat", "item": 9}, "–", {"price": 5_000_000}, DEPENDS],
        [{"text": "Meat", "item": "Meat"}, "–", {"price": 62, "note": "100 for 6,200"}, FEW],
        ["Not read", "–", "–", "–"]]
    assert table["rows"][5] == {"cells": ["Not read", "–", "–", "–"], "tone": "unknown"}  # nothing to open
    assert lines == [BELOW]


def test_the_player_s_own_shop_shows_both_values_in_columns_of_their_own():
    """Criterion 8."""
    page, _, _ = shown()
    table, lines = shop_of(drawn(page, (), -10, 10, open_shop(*SIX_ROWS, own=True)))
    assert table["columns"] == ["Item", "Deal", "Recorded", "Market, sold", "Market, listed"] and lines == [BELOW]
    assert [r["cells"][3:] for r in table["rows"]] == [
        [{"price": 1000, "note": IN_3}, {"price": 1100, "note": BY_8}], [FEW, {"price": 50, "note": BY_8}], [{"price": 60, "note": IN_3}, FEW], [DEPENDS, DEPENDS], [FEW, FEW],
        ["–", "–"]]


@pytest.mark.parametrize("shown_value, against", CHOICES)
@pytest.mark.parametrize("own", [False, True])
def test_either_choice_changes_its_own_part_of_the_page_alone(monkeypatch, shown_value, against, own):
    """Criterion 5, in "Shop open now" and for who lists the item now."""
    choose(monkeypatch, shown_value, against)
    page, store, _ = shown()
    rows = [on_sale("Opal", 1050, 1190, 1300), on_sale("Garnet", 430, None, 450), on_sale("Topaz", 640, 520)]
    cells = [r["cells"] for r in shop_of(drawn(page, (), -10, 10, open_shop(*rows, own=own)))[0]["rows"]]
    assert [c[1] if isinstance(c[1], str) else c[1]["text"] for c in cells] == (["-19%", "-4%", "–"] if against == "listed" else ["-12%", "-4%", "+23%"])
    if not own:
        assert [c[3] for c in cells] == [{"price": 1190, "note": IN_3}, FEW if shown_value == "sold" else {"price": 450, "note": BY_8}, {"price": 520, "note": IN_3}]
    for n in range(3):
        visited(store, f"Buyer {n}", NOW - 60, ("Opal", 2000, {"sold": True}))
    page.search("Opal")
    (table,) = [t for t in of("table", drawn(page)) if t["columns"][0] == "Seller"]
    assert table["columns"][2] == f"Against {'listed' if against == 'listed' else 'sold'}"
    assert [r["cells"][2]["text"] for r in table["rows"]] == (["-10%", "0%", "+20%"] if against == "listed" else ["-55%", "-50%", "-40%"])


def test_a_name_of_several_items_has_no_market_value_in_the_open_shop():
    page, _, _ = shown()
    table, lines = shop_of(drawn(page, (), -10, 10, open_shop(on_sale("Leaf", 5, why="several", category=""), days=1)))
    assert table["rows"][0]["cells"][1:] == ["–", {"price": 5}, {"text": "–", "note": "several items have this name"}]
    assert lines == [BELOW.replace("7 days", "day")]


def test_no_deal_is_green_or_red_in_the_player_s_own_shop_nor_in_an_item_opened_there():
    page, store, _ = shown()
    mine = open_shop(*SIX_ROWS, own=True, title="")
    given = (), -10, 10, mine
    parts = drawn(page, *given)
    assert parts[2]["title"] == "Your shop" and "tone" not in parts[2]  # a web page writes a tone's word before the title: "info Your shop"
    assert [r["cells"][1] for r in shop_of(parts)[0]["rows"][:3]] == [{"text": "-12%", "chip": True}, {"text": "+20%", "chip": True}, {"text": "SOLD", "tone": "info", "chip": True}]
    actions_of(page.parts(*given))["click"]["shop 1 Opal"]()
    section = drawn(page, *given)[2]
    assert len(of("chart", section["parts"][0]["rows"][0]["detail"])) == 1
    assert '"good"' not in json.dumps(section) and '"bad"' not in json.dumps(section)
    assert '"good"' in json.dumps(drawn(page, (), -10, 10, open_shop(*SIX_ROWS))[2]["parts"][0]["rows"][0]["detail"])


@pytest.mark.parametrize("why, words", [("none in sight", "No player shop in sight. Open one in the game, and its rows show here with their market value."),
                                        ("seller not read", "The seller's name is not read, so nothing is recorded.")])
def test_without_a_shop_the_section_and_its_table_hold_their_place(why, words):
    page, _, _ = shown()
    opened = drawn(page, (), -10, 10, open_shop(*SIX_ROWS))
    closed = drawn(page, (), -10, 10, open_shop(open=False, why=why, seller=None, title=None))
    assert closed[2] == {"type": "section", "title": "Shop open now", "parts": [{"type": "table", "columns": ["Item", "Deal", "Recorded", "Market value"], "rows": [], "empty": words}]}
    assert [p["type"] for p in closed] == [p["type"] for p in opened] and opened[2]["parts"][0]["type"] == "table"


def test_an_open_shop_with_no_row_read_says_so():
    page, _, _ = shown()
    assert shop_of(drawn(page, (), -10, 10, open_shop()))[0]["empty"] == "No row of this shop is read."


def test_an_item_opened_in_the_shop_is_there_again_when_the_shop_is():
    page, _, _ = shown()
    shop_open = (), -10, 10, open_shop(*SIX_ROWS)
    rows = lambda: shop_of(drawn(page, *shop_open))[0]["rows"]  # noqa: E731
    assert rows()[0]["id"] == "shop 1 Opal" and rows()[0]["detail"][0]["pieces"] == [{"text": OPENING}]
    actions_of(page.parts(*shop_open))["click"]["shop 1 Opal"]()
    assert "Average sold" in rows()[0]["detail"][0]["columns"]
    page.search("a")
    assert shop_of(drawn(page))[0]["rows"] == []  # the shop is closed
    assert "Average sold" in rows()[0]["detail"][0]["columns"] and drawn(page)[0]["value"] == "a"


def test_the_verdict_on_the_hovered_item_stands_under_the_shop_s_table():
    page, _, _ = shown()
    lines = shop_of(drawn(page, (), -10, 10, open_shop(*SIX_ROWS), "Making it costs more."))[1]
    assert lines[0] == "Making it costs more." and len(lines) == 2
    assert len(shop_of(drawn(page, (), -10, 10, open_shop(*SIX_ROWS)))[1]) == 1


# An item opened under its row (criterion 7's part that needs no browser)

def test_a_click_on_a_row_opens_the_item_under_it_and_another_drawing_leaves_it_open():
    page, store, _ = shown()
    before = items_of(drawn(page))["rows"][0]
    assert before["id"] == "item 1 Opal" and before["detail"] == [{"type": "row", "pieces": [{"text": OPENING}], "tone": "neutral"}]
    click(page, "item 1 Opal")
    after = items_of(drawn(page))["rows"][0]
    assert after["id"] == before["id"] and [p["type"] for p in after["detail"]] == ["table", "chart", "table"]
    assert "Item" not in after["detail"][0]["columns"]  # the row above names it
    page.search("a")
    page.newest_page(0)
    visited(store, "Seller D", NOW - 5, *[("Topaz", n) for n in range(1, 9)])  # now the most listed: Opal's row is further down
    rows = items_of(drawn(page))["rows"]
    assert rows[0]["cells"][0]["text"] == "Topaz" and rows[0]["detail"][0]["type"] == "row"
    opal = next(r for r in rows if r["id"] == "item 1 Opal")
    assert opal["detail"][0]["type"] == "table" and drawn(page)[0]["value"] == "a"


def test_a_row_of_the_newest_listings_opens_too_and_the_same_item_twice_has_two_rows():
    page, _, _ = shown()
    newest = lambda: next(t for t in of("table", drawn(page)) if t.get("id") == "newest")["rows"]  # noqa: E731
    first, second = [r["id"] for r in newest() if r["cells"][0]["text"] == "Opal"][:2]
    assert first != second
    click(page, second)
    assert [r["detail"][0]["type"] for r in newest() if r["id"] in (first, second)] == ["row", "table"]


def test_the_two_rows_clicked_last_hold_their_item():
    page, _, _ = shown()
    ids = [r["id"] for r in items_of(drawn(page))["rows"][:3]]
    for id in ids:
        click(page, id)
    assert [r["detail"][0]["type"] for r in items_of(drawn(page))["rows"][:3]] == ["row", "table", "table"]


# What names an item, and what the host takes (criteria 8 and 9)

def _cells(part, found):
    for inner in part.get("parts", []):
        _cells(inner, found)
    for one in part.get("rows", []):
        found.append((part["columns"], one["cells"]))
        for inner in one.get("detail", []):
            _cells(inner, found)
    return found


def test_every_cell_that_names_an_item_asks_for_its_icon():
    page, _, _ = shown()
    click(page, "item 1 Opal")
    named = {"list": {}, "newest": set(), "in full": {}}
    for asked in ("", "Opal"):
        page.search(asked)
        for part in drawn(page):
            for columns, cells in _cells(part, []):
                by_column = dict(zip(columns, cells))
                assert all(column == "Item" or not isinstance(cell, dict) or "item" not in cell for column, cell in by_column.items())
                if "Item" in by_column:
                    where = "newest" if "Seen" in columns else "in full" if "Average sold" in columns else "list"
                    pair = (by_column["Item"]["text"], by_column["Item"]["item"])
                    named[where].update({pair} if where == "newest" else [pair])
    assert named["list"] == {"Opal": 7, "Stone Golem Hat": 9, "Meat": "Meat", "Garnet": "Garnet", "Topaz": "Topaz"} and named["in full"] == {"Opal": 7}
    assert named["newest"] == {("Opal", 7), ("Opal", "Opal"), ("Stone Golem Hat", 9), ("Meat", "Meat"), ("Garnet", "Garnet"), ("Topaz", "Topaz")}  # a listing says its own


def longest_store():
    """60 names of 80 letters or more in 40 shops with the longest texts there can be, one of them the player's; the same texts everywhere."""
    store, called = Store(":memory:"), ["\U0001F600" * 90 + f" {n:04}" for n in range(60)]
    for v in range(40):
        rows = [(name, 9_000_000 + k * v, {"per_bundle": 7, "count": 100}) for k, name in enumerate(called)]
        visited(store, "W" * 300 + str(v), NOW - 60 - v, *rows, title="W" * 600, map="W" * 300, channel=20, own=v == 0,
                was={(name, row["price"] / 7): 1e9 for name, row in ((n, {"price": 9_000_000 + k * v}) for k, n in enumerate(called))})
    return store, called


def test_the_longest_texts_everywhere_are_a_drawing_the_host_takes():
    """Criterion 9, with a shop of six rows open and a verdict on the item hovered. At the most, a tenth of the letters are left."""
    store, called = longest_store()
    page, most = Page(store, Clock()), checks.Count()
    rows = [on_sale(name, 2**52 + n, 2**52 - n, 2**52 - n, per_bundle=7, sold=n == 5) for n, name in enumerate(called[:6])]
    given = ("x" * 900,) * 3, -10, 10, open_shop(*rows, seller="W" * 300, title="W" * 600), "y" * 900
    # every name (a list with two items open), one name by its first letters that others have too, and one whole name
    for asked in ("", "\U0001F600" * 90, called[0]):
        page.search(asked)
        for id in [k for k in actions_of(page.parts(*given))["click"] if k.startswith(("shop ", "item ", "new "))][:3]:
            actions_of(page.parts(*given))["click"][id]()
        count, parts = checks.Count(), json.loads(json.dumps([p.message() for p in page.parts(*given)]))
        checks.check_panel(parts, count, "web panel")
        assert len(json.dumps(parts)) < 200_000 and json.dumps(parts).count("\"chart\"") == (3 if asked == called[0] else 2), asked[-5:]
        most = checks.Count(*(max(a, b) for a, b in zip(vars(most).values(), vars(count).values())))
    assert 14_000 < most.letters < 18_000 and most.entries < 700 and most.points < 1_500 and most.ids < 60, most


def test_no_item_s_name_is_cut_since_its_icon_is_asked_for_by_it():
    assert max(len(item.name) for item in items.table()) <= paging.NAME


@pytest.mark.parametrize("statement", [
    "update listings set price = 1e400", "update listings set price = -5", "update listings set price = 9007199254740993", "update listings set price = 0",
    "update listings set price = 'dear'", "update listings set per_bundle = 0", "update listings set count = 9e300", "update listings set name = char(55357) || name",
    "update listings set item_id = -4", "update listings set item_id = 'x'", "update listings set category = null", "update listings set was = 1e400",
    "update visits set seen = 1e300", "update visits set seen = -1e300", "update visits set channel = 'four'", "update visits set title = null, map = null",
    "update visits set seller = ''", "update sales set each = 1e400", "update sales set items = 0", "update sales set items = 9e300", "update sales set time = 1e300"])
def test_a_wrong_field_in_the_store_refuses_no_drawing(statement, capsys):
    """Criterion 9 and the spec's "a drawing is never refused for one bad field": every kind of wrong value, in every row or in one."""
    for where in ("", " where rowid = 1"):
        page, store, _ = shown()
        visited(store, "Hero A", NOW - 60, ("Opal", 800), own=True)
        store._db.execute(statement + where)
        for asked in ("", "Opal"):
            page.search(asked)
            for id in list(actions_of(page.parts())["click"]):
                if id.startswith(("item 1 Opal", "new ")):
                    click(page, id)
            parts = drawn(page)
            assert [p["type"] for p in parts][:1] == ["input"] and len(parts) == 5


@pytest.mark.parametrize("statement, seen", [
    ("update listings set price = 1e400 where rowid = 1", 2), ("update listings set price = 9007199254740993 where rowid = 1", 2),
    ("update listings set count = 9e300", 0), ("update listings set was = 1e400", 0), ("update visits set seen = 1e12 where rowid = 1", 1),
    ("update visits set channel = 'four', title = null, map = null", 0), ("update listings set item_id = 'x'", 0)])
def test_one_wrong_field_shows_as_a_dash_and_costs_nothing_else(statement, seen, capsys):
    """`seen`: how many cells of the first shop's rows for Opal must be a dash, in the list and among the newest listings."""
    page, store, _ = shown()
    store._db.execute(statement)
    parts = drawn(page)
    assert "could not be drawn" not in json.dumps(parts) and capsys.readouterr().out == ""
    newest = next(t for t in of("table", parts) if t.get("id") == "newest")
    dashes = [cell for r in newest["rows"] if r["cells"][0]["text"] == "Opal" for cell in r["cells"][1:] if isinstance(cell, dict) and cell.get("text") == "–"]
    if "count" in statement:
        assert len(dashes) == 3  # "in stock" of the three that are not sold
    else:
        assert len(dashes) == (1 if seen else 0)


def test_an_item_whose_figures_cannot_be_worked_out_costs_the_list_its_figures_alone(capsys):
    page, store, clock = shown()
    store._db.execute("update listings set price = -5 where rowid = 1")
    for _ in range(3):
        rows = {r["cells"][0]["text"]: r["cells"] for r in items_of(drawn(page))["rows"]}
        clock.now += KEPT
    assert len(rows) == 5 and rows["Opal"][1:] == ["–"] * 5 and rows["Garnet"][3] == {"price": 60}
    said = capsys.readouterr().out
    assert said.count("could not be drawn") == 1 and "Opal" not in said


def test_words_the_player_types_can_be_anything():
    page, _, _ = shown()
    for typed in ("\ud800", "x" * 200, "\U0001F600" * 200, "%", "'", "\x00", "   "):
        page.search(typed)
        assert len(drawn(page)) == 5
    page.search("Two-handed Blunt Weapon Attack Scroll: Greater")
    assert drawn(page)[0]["value"] == "Two-handed Blunt Weapon Attack Scroll: Greater"  # whole, so that Search asks for it again


# Sections apart (criterion 10)

@pytest.mark.parametrize("section, builds", [(1, "status"), (2, "shop_section"), (3, "items_section"), (4, "newest_section")])
def test_a_section_that_fails_leaves_the_others_and_is_logged_once_without_the_store_s_words(section, builds, monkeypatch, capsys):
    page, store, clock = shown()
    page.parts()
    clock.now += KEPT
    whole, good = drawn(Page(store, clock)), getattr(Page, builds)
    monkeypatch.setattr(Page, builds, lambda *_: {}["Seller A"])
    for _ in range(5):
        parts = drawn(page)
        clock.now += RETRY + 1
        assert "could not be drawn" in json.dumps(parts[section]) and parts[section]["title"] and parts[section]["type"] == "section"
        assert [p for n, p in enumerate(parts) if n != section] == [p for n, p in enumerate(whole) if n != section]
    said = capsys.readouterr().out
    assert said.count("could not be drawn: KeyError") == 1 and "line" in said and "Seller A" not in said.replace('{}["Seller A"]', "")
    monkeypatch.setattr(Page, builds, good)
    clock.now += RETRY + 1
    assert drawn(page)[section]["type"] == whole[section]["type"] and "could not" not in json.dumps(drawn(page))


def test_an_opened_item_that_fails_leaves_the_list(monkeypatch, capsys):
    page, _, _ = shown()
    monkeypatch.setattr(prices, "item", lambda *_: 1 / 0)
    click(page, "item 1 Opal")
    rows = items_of(drawn(page))["rows"]
    assert "could not be drawn" in json.dumps(rows[0]["detail"]) and len(rows) == 5 and "ZeroDivisionError" in capsys.readouterr().out


# Built only when something changed (criterion 11)

class Counted:
    """The store, counting each question for its listings."""

    def __init__(self, store):
        self.store, self.asked = store, 0

    def __getattr__(self, name):
        self.asked += name in ("listings", "items", "sales", "own_listings")
        return getattr(self.store, name)


def test_ten_drawings_with_nothing_changed_read_the_store_as_one_does():
    _, store, clock = shown()
    counted = Counted(store)
    page = Page(counted, clock)
    first = drawn(page)
    once = counted.asked
    assert once > 0
    for _ in range(9):
        clock.now += 0.1
        assert drawn(page) == first
    assert counted.asked == once


@pytest.mark.parametrize("change", ["a write", "a search", "a click", "a category", "a page", "a newest page", "the thresholds", "a minute", "the clock set back"])
def test_each_change_builds_the_page_again(change):
    _, store, clock = shown()
    counted = Counted(store)
    page = Page(counted, clock)
    page.parts()
    once, given = counted.asked, ()
    if change == "a write":
        visited(store, "Seller D", NOW, ("Opal", 5))
    elif change == "a search":
        page.search("Opal")
    elif change == "a click":
        page.unfold("item 1 Opal")
    elif change == "a category":
        page.choose("kind Equip")
    elif change == "a page":
        page.items_page(3)
    elif change == "a newest page":
        page.newest_page(3)
    elif change == "the thresholds":
        given = ((), -30, 30)
    else:
        clock.now += KEPT if change == "a minute" else -KEPT
    page.parts(*given)
    assert counted.asked > once


def test_the_open_shop_is_built_again_when_it_changes_and_the_lists_are_not(monkeypatch):
    _, store, clock = shown()
    page, built = Page(store, clock), []
    for name in ("shop_section", "items_section", "newest_section"):
        monkeypatch.setattr(Page, name, lambda *given, real=getattr(Page, name), name=name: built.append(name) or real(*given))
    page.parts()
    page.parts((), -10, 10, open_shop(*SIX_ROWS))
    page.parts((), -10, 10, open_shop(*SIX_ROWS))  # the plugin makes it anew for each drawing
    page.parts((), -10, 10, open_shop(*SIX_ROWS), "A verdict.")
    assert built == ["shop_section", "items_section", "newest_section", "shop_section", "shop_section"]


def test_a_problem_alone_reads_no_listings_again():
    _, store, clock = shown()
    counted = Counted(store)
    page = Page(counted, clock)
    page.parts()
    once = counted.asked
    assert "no disk" in json.dumps(drawn(page, ("no disk",))) and counted.asked == once


# What a hover read, in an item's details (work item 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover, criteria 19 and 20)

def read(n):
    """The words for what `test_market_checks.numbers(n)` reads."""
    return f"DEX {6 + n} (+{n}), MaxMP 5, Weapon Def. 83, 0 slots left"


ASKS = "not checked"
SOLD_TITLE = "Sold in the last 7 days"


def details(store, day, name="Blue Avenger"):
    """An item's details on that day, an hour after its visits: its table of listings and its table of sold pieces, each its rows by column."""
    page = Page(store, Clock(day * DAY + 3600))
    page.search(name)
    tables = [t for t in of("table", drawn(page)) if t["columns"][0] in ("Seller", "Price, each")]
    return [[dict(zip(t["columns"], r["cells"])) for r in t["rows"]] for t in tables]


def noted(rows):
    """What each line says of its stats, with the note under them."""
    return [(r["Stats"], None) if isinstance(r["Stats"], str) else (r["Stats"]["text"], r["Stats"].get("note")) for r in rows]


def sold_on(shop, day):
    """The lines of the sold table on that day: (stats, how many rows, the day the sale was seen)."""
    _, sold = details(shop.store, day)
    assert all(r["Seller"]["text"] == "Seller D" for r in sold)
    return [(stats, int((note or "1").split()[0]), int(r["Sold"]["time"] // DAY)) for r, (stats, note) in zip(sold, noted(sold))]


def visits_of(*days):
    """A shop seen on several days, each (day, its rows, those hovered, more for `Shop.come`)."""
    shop = Shop()
    for day, text, *more in days:
        shop.come(day, text, more[0] if more else (), **(more[1] if len(more) > 1 else {}))
    return shop


def test_an_item_s_details_show_the_stats_of_each_checked_piece_for_sale_and_sold():
    shop = visits_of((1, "ABB", (1, 3)), (2, "aBB"))
    listed, sold = details(shop.store, 2)
    assert noted(listed) == [(read(3), "slot 3"), (ASKS, None)] and [r["Price, each"]["price"] for r in listed] == [66_000] * 2
    assert noted(sold) == [(read(1), None)]
    assert sold[0] == {"Price, each": {"price": 65_000}, "Stats": sold[0]["Stats"], "Seller": {"text": "Seller D", "note": "Made-up wares"},
                       "Where": "Ch ? · Free Market <1>", "Sold": {"time": 2 * DAY, "time_form": "age"}}
    page = Page(shop.store, Clock(2 * DAY + 3600))
    page.search("Blue Avenger")
    assert "These prices mix clean and scrolled pieces, also pieces that were not checked, and no deal is marked." in json.dumps(of("row", drawn(page)))


@pytest.mark.parametrize("text, hover, expected", [
    ("BB", (1, 2), [(read(1), "slot 1"), (read(2), "slot 2")]), ("BBB", (2,), [(read(2), "slot 2"), (ASKS, "2 rows")]), ("BB", (), [(ASKS, "2 rows")]),
    ("BACDEF BGHIJK", (7,), [(read(7), None), (ASKS, None)])])  # on two pages, of which the last has no certain number
def test_alike_rows_of_one_shop_have_a_line_for_each_checked_one_and_one_for_the_others(text, hover, expected):
    listed, _ = details(visits_of((1, text, hover)).store, 1)
    assert noted([r for r in listed if r["Price, each"]["price"] == 66_000]) == expected


def test_a_check_that_ended_is_not_shown():
    shop = Shop()
    shop.come(1, "AB", True, stay=True)
    shop.see("AC")
    shop.see("AB")
    shop.leave()
    assert noted(details(shop.store, 1)[0]) == [(read(1), "slot 1"), (ASKS, None), (ASKS, None)]  # C was listed too


def test_alike_rows_of_which_one_was_read_with_another_count_show_each_check_once():
    store, name = Store(":memory:"), "Blue Avenger"
    visited(store, "Seller D", DAY, (name, 5), (name, 5, {"count": 2}))
    store._db.execute("insert into checks values (1, ?, null, 5, 1, '[[\"DEX\", 9, 3]]', 7, 6, null, null, ?, null, 0, 1)", (name, DAY))
    assert noted(details(store, 1)[0]) == [("DEX 9 (+3), 7 slots left", "slot 1"), (ASKS, None)]


def test_alike_rows_of_which_one_was_read_with_another_count_are_as_many_as_the_slots():
    shop = Shop()
    rows = [row("Blue Avenger", 5, category="Equip"), row("Blue Avenger", 5, category="Equip", count=2)]
    for _ in range(2):
        shop.look(rows)
    shop.leave()
    assert [one["alike"] for one in shop.store.checked_listings("Blue Avenger")] == [1, 1]


def test_an_item_that_needs_no_hover_has_no_stats_and_no_sold_table():
    page, _, _ = shown()
    for name in ("Opal", "Stone Golem Hat"):
        page.search(name)
        assert all("Stats" not in t["columns"] for t in of("table", drawn(page))) and SOLD_TITLE not in json.dumps(drawn(page))


@pytest.mark.parametrize("change", ["drop table checks", "drop table slots", "alter table checks drop column slot"])
def test_a_database_from_before_the_checks_opened_for_reading_only_gives_its_listings(change, tmp_path):
    store = Store(tmp_path / "scans.sqlite3")
    shop = Shop(store)
    shop.come(1, "ABB", True)
    shop.come(2, "aBB")
    store._db.execute(change)
    store._db.commit()
    store.close()
    reading = Store.read_only(tmp_path / "scans.sqlite3")
    listed, sold = details(reading, 2)
    reading.close()
    assert noted(listed) == [(ASKS, "2 rows")] and noted(sold) == [(ASKS, None)]


# The sold table: one line for each piece, whatever visits and hovers there were

@pytest.mark.parametrize("days, on, expected", [
    ([(1, "AB", True), (2, "aB"), (3, "aB")], 3, [(read(1), 1, 2)]),  # for sale, sold, sold again
    ([(1, "AB", True), (2, "aB"), (4, "aB"), (8, "aB"), (10, "aB")], 10, []),  # 8 days after the sale, though another visit shows it
    ([(1, "aB"), (2, "aB", (1,))], 2, [(read(1), 1, 1)]),  # hovered when it was sold already
    ([(1, "aB"), (5, "aB"), (9, "aB", (1,))], 9, []),  # the same, and seen sold too long ago
    ([(1, "AB", True), (5, "AB"), (6, "aB")], 9, [(read(1), 1, 6)]),  # hovered 8 days ago, sold 3 days ago
    ([(1, "ABB", True), (2, "Abb")], 2, [(read(2), 1, 2), (read(3), 1, 2)]),  # two alike, both checked
    ([(1, "ABBB", (3,)), (2, "Abbb")], 2, [(read(3), 1, 2), (ASKS, 2, 2)]),  # one checked and two not
    ([(1, "ABB"), (2, "AbB"), (3, "Abb")], 3, [(ASKS, 1, 3), (ASKS, 1, 2)]),  # one after the other, neither hovered
])
def test_each_sold_piece_has_one_line(days, on, expected):
    assert sold_on(visits_of(*days), on) == expected


@pytest.mark.parametrize("numbers_read, lines", [(1, [(read(1), 1, 2)]), (9, [(read(9), 1, 3), (read(1), 1, 2)])])
def test_a_sold_row_hovered_again_is_the_same_piece_only_with_the_same_stats(numbers_read, lines):
    shop = visits_of((1, "AB", True), (2, "aB"))
    shop.come(3, "aB", stay=True, title="")  # its title is not read: the check is not taken over
    shop.see("aB", hover=(1,), read=numbers_read, title="")
    shop.leave()
    assert shop.rows_of("select count(distinct read) from checks where price = 65000") == [(2,)]
    assert sold_on(shop, 3) == lines


@pytest.mark.parametrize("hovered", [(True, True), (False, False), (True, False), (False, True)])  # the first of the two, and the other one
@pytest.mark.parametrize("sold, cleared, again", [("AbB", "AB", "Ab"), ("AbBDEF ", "ABDEF", "AbDEF"), ("AbBDEF GH", "ABDEFG H", "AbDEFG H"), ("AbBDEF GH", "ABDEF", "AbDEF")])
def test_one_sold_and_cleared_since_and_another_sold_later_are_two(sold, cleared, again, hovered):
    first, other = hovered
    shop = visits_of((1, sold.replace("b", "B"), (2,) if first else ()), (2, sold))
    shop.come(3, cleared, (2,) if other else ())
    shop.come(4, again)
    assert sold_on(shop, 4) == [(read(2) if other else ASKS, 1, 4), (read(2) if first else ASKS, 1, 2)]


@pytest.mark.parametrize("between", ["ABCDEF ", "ABCDEF MN", "A.CDEF ", "ABCDEF|.HIJKL|MN"])
def test_a_visit_that_did_not_see_the_sold_row_does_not_make_it_a_second_sale(between):
    whole = "ABCDEF|gHIJKL|MN"
    assert sold_on(visits_of((1, whole), (2, between), (3, whole)), 3) == [(ASKS, 1, 1)]


@pytest.mark.parametrize("days, on, expected", [
    # the last page read after a visit that had not seen it: `7?`, though the one before shows that it is the third
    ([(1, "ABCDEF|gHIJKL|"), (2, "ABCDEF MN"), (3, "ABCDEF|gHIJKL|MN")], 3, [(ASKS, 1, 1)]),
    ([(1, "ABCDEF|gHIJKL|"), (2, "ABCDEF MN"), (3, "ABCDEF|gHIJKL|MN", (7,))], 3, [(read(7), 1, 1)]),
    ([(1, "ABCDEF gH"), (2, "ABCDEF M"), (3, "ABCDEF|gHIJKL|M")], 3, [(ASKS, 1, 1)]),  # it grew by a page that only the visit after shows
])
def test_a_page_that_was_not_seen_does_not_make_its_sold_row_a_second_sale(days, on, expected):
    assert sold_on(visits_of(*days), on) == expected


def test_a_piece_hovered_when_sold_that_is_another_one_is_not_counted_again_once_both_are_in_sight():
    shop = visits_of((1, "ABCDEF|bHIJKL|", (7,)))
    shop.come(2, "ABCDEF bN", stay=True)
    shop.see("ABCDEF bN", (7,), read=9)
    shop.leave()
    shop.come(3, "ABCDEF|bHIJKL|bN")
    assert sold_on(shop, 3) == [(read(9), 1, 2), (read(7), 1, 1)]


@pytest.mark.parametrize("days, on, expected", [
    ([(1, "AbB"), (4, "Abb"), (7, "Abb", (2,))], 7, [(ASKS, 1, 4), (read(2), 1, 1)]),  # its slot was sold on day 1
    ([(1, "AbB"), (4, "Abb"), (7, "Abb", (3,))], 7, [(read(3), 1, 4), (ASKS, 1, 1)]),
    ([(1, "AbB"), (3, "A.b"), (5, "Abb"), (7, "Abb", (2,))], 7, [(ASKS, 1, 5), (read(2), 1, 1)]),  # not read in between
    ([(1, "AbBC"), (3, "AbbC"), (5, "bbC"), (7, "bbC", (2,))], 7, [(read(2), 1, 3), (ASKS, 1, 1)]),  # A was taken out: slot 2 had another piece before
    ([(1, "bBb"), (3, "bbb"), (5, "bb"), (7, "bb", (2,))], 7, [(read(2), 1, 3), (ASKS, 2, 1)]),  # one of three went: nobody can say which stood there
    ([(1, "bBb"), (3, "bbb"), (5, "bb"), (7, "bb", (1,))], 7, [(read(1), 1, 3), (ASKS, 2, 1)]),
    ([(1, "bB"), (2, ".b", (2,))], 2, [(read(2), 1, 2), (ASKS, 1, 1)]),  # its slot was for sale on day 1, so that sale is another's
])
def test_a_piece_hovered_when_sold_has_the_date_of_its_slot(days, on, expected):
    assert sold_on(visits_of(*days), on) == expected


def test_two_pieces_of_the_same_stats_with_other_slots_left_are_two():
    shop = visits_of((1, "AbB", (2,)), (2, "Abb", (3,)))
    shop.store._db.execute("update checks set slots = 5, stats = (select stats from checks where visit = 1) where visit = 2 and slot = 3")
    assert sorted((one["time"] // DAY, one["check"].slots) for one in shop.store.sold("Blue Avenger")) == [(1, 0), (2, 5)]


@pytest.mark.parametrize("day, given, place, sold", [
    (3, {}, None, [(ASKS, 1, 1)]), (3, {"title": "Other wares"}, None, [(ASKS, 1, 3), (ASKS, 1, 1)]), (3, {"title": ""}, None, [(ASKS, 1, 1)]),
    (3, {}, "Free Market <2>", [(ASKS, 1, 3), (ASKS, 1, 1)]), (7.9, {}, None, [(ASKS, 1, 1)]), (9, {}, None, [(ASKS, 1, 9)])])
def test_a_shop_set_up_anew_counts_its_sold_rows_from_nothing(day, given, place, sold):
    """The same shop as for the checks of earlier visits: another title or map, or more than 7 days without a visit, is another one."""
    shop = visits_of((1, "ABb"))
    shop.place = place or shop.place
    shop.come(day, "ABb", **given)
    assert sold_on(shop, day) == sold


def test_what_was_not_read_in_one_visit_does_not_join_two_shops():
    shop = visits_of((1, "ABb"), (2, "ABb", (), {"title": ""}), (3, "ABb", (), {"title": "Other wares"}), (4, "ABb", (), {"title": ""}))
    assert [day for _, _, day in sold_on(shop, 4)] == [2, 1]
    shop = visits_of((1, "ABb"), (5, "ABb", (), {"title": ""}), (9, "ABb"))  # the visit between does not count for the 7 days
    assert len(shop.store.sold("Blue Avenger")) == 2


def test_a_visit_written_by_an_older_leafpeek_says_nothing_of_what_was_cleared():
    shop = visits_of((1, "aB"), (2, "BC"), (3, "aB"))
    assert len(sold_on(shop, 3)) == 2
    shop.store._db.execute("delete from slots where visit = 2")
    assert sold_on(shop, 3) == [(ASKS, 1, 1)]


def test_a_visit_written_again_adds_no_line():
    shop = visits_of((1, "ABB", (2,)), (2, "Abb"))
    before = sold_on(shop, 2)
    shop.store.write(shop.analyzer.visits.ended["Seller D", None], True, [], {})
    assert sold_on(shop, 2) == before and len(before) == 2


def test_a_second_hover_that_replaced_the_first_on_a_sold_row_is_no_second_piece():
    shop = Shop()
    shop.come(1, "aB", (1,), stay=True)
    shop.see("aB", hover=(1,), read=9)
    shop.leave()
    assert shop.rows_of("select count(*) from checks where sold = 1") == [(2,)]
    assert sold_on(shop, 1) == [(read(9), 1, 1)]


def test_a_sale_in_the_player_s_own_shop_is_one_line():
    shop = Shop()
    for _ in range(2):
        shop.come(1, "ABB", stay=True, seller=ME)
    shop.come(1, "ABB", (1,), stay=True, seller=ME)
    for _ in range(3):
        shop.look(letters("aBb"), seller=ME)
    shop.leave()
    _, sold = details(shop.store, 1)
    assert noted(sold) == [(read(1), None), (ASKS, None)] and {r["Seller"].get("unit") for r in sold} == {"your shop"}


def test_a_sale_below_the_first_page_of_the_own_shop_is_a_line_before_a_listing_says_it():
    """A row that sells out of the top's sight ends no part of the visit, so the listing still says that it is for sale."""
    shop = Shop()
    for _ in range(3):
        shop.come(1, "ABCDEF GH", (7,), stay=True, seller=ME)
    for _ in range(2):
        shop.see("ABCDEF gH", seller=ME)
    shop.leave()
    assert shop.rows_of("select sum(sold), sum(price = 71000) from listings") == [(0, 1)]
    listed, sold = details(shop.store, 1)
    assert noted(sold) == [(read(7), None)] and 71_000 not in [r["Price, each"]["price"] for r in listed]


def own_shop_open(text, hovered, *then):
    """The own shop, open for 10 hours before anything changes in it. `then`: what it shows after, each a page, its scroll bar, and in how many pictures."""
    shop = Shop()
    for hover in ((), (), hovered):
        shop.come(1, text, hover, stay=True, seller=ME)
    shop.now = shop.analyzer.visits.open.seen = DAY + 36_000
    for page, bar, *pictures in then:
        for _ in range(pictures[0] if pictures else 3):
            shop.look(letters(page), bar=bar, seller=ME)
    shop.leave()
    return shop


def own_sales(shop):
    """Each sale: its price in thousands, the hour of the day it is dated, how many rows, and what a hover read."""
    return sorted([(one["price"] // 1000, int((one["time"] % DAY) // 3600), one["rows"], one["check"] and one["check"].stats[0][2]) for one in shop.store.sold("Blue Avenger")], key=str)


@pytest.mark.parametrize("text, hovered, then, expected", [
    ("ABC", (), [("AbC", WHOLE)], [(66, 10, 1, None)]), ("ABC", (2,), [("AbC", WHOLE)], [(66, 10, 1, 2)]),
    ("bBC", (), [("bbC", WHOLE)], [(66, 0, 1, None), (66, 10, 1, None)]), ("bBC", (2,), [("bbC", WHOLE)], [(66, 0, 1, None), (66, 10, 1, 2)]),  # one sold long ago
    ("BBC", (1,), [("bbC", WHOLE)], [(66, 10, 1, 1), (66, 10, 1, None)]),  # of two that sold together one was hovered
    ("ABC", (), [(".BC", WHOLE), ("AbC", WHOLE)], [(66, 10, 1, None)]),
    # G sells on the last page, hours before A, and is listed for sale; it can be cleared before that page is seen again, so only the first part can say so
    ("ABCDEF GH", (), [("GH", END), ("gH", END), ("aBCDEF", TOP), ("H", END)], [(65, 10, 1, None), (71, 0, 1, None)]),
    ("ABCDEF GH", (), [("GH", END), ("gH", END), ("aBCDEF", TOP), ("gH", END)], [(65, 10, 1, None), (71, 0, 1, None)]),
    ("ABCDEF GH", (), [("GH", END), ("gH", END), ("aBCDEF", TOP, 1), ("gH", END), ("aBCDEF", TOP, 1), ("H", END)], [(65, 10, 1, None), (71, 0, 1, None)]),
])
def test_a_sale_in_the_own_shop_has_the_time_it_was_first_seen_hovered_or_not(text, hovered, then, expected):
    """The part of the visit that ends with the sale began 10 hours before it."""
    assert own_sales(own_shop_open(text, hovered, *then)) == expected


@pytest.mark.parametrize("hovered", [(), (7,)])
@pytest.mark.parametrize("next_day", [None, "ABCDEF gH", "ABCDEF H"])
def test_a_sale_in_the_last_part_of_the_own_shop_s_visit_counts_once(hovered, next_day):
    """No part comes after it, so it says sold where its listing can still say for sale. The next visit's listing says sold too, or no longer has the piece."""
    shop = own_shop_open("ABCDEF GH", hovered, ("gH", END))
    assert shop.rows_of("select count(*), sum(sold) from slots where price = 71000") == [(1, 1)]
    if next_day:
        for _ in range(2):
            shop.come(2, next_day, stay=True, seller=ME)
        for _ in range(2):
            shop.look(letters(next_day.split()[1]), bar=END, seller=ME)
        shop.leave()
        assert shop.rows_of("select sum(sold) from listings where price = 71000 and visit = 2") == [(1 if "g" in next_day else None,)]
    assert own_sales(shop) == [(71, 0, 1, 7 if hovered else None)]


def test_a_sale_that_only_the_slots_tell_of_is_a_line():
    """As above, and nobody hovered it."""
    shop = Shop()
    for _ in range(3):
        shop.come(1, "ABCDEF GH", stay=True, seller=ME)
    for _ in range(2):
        shop.see("ABCDEF gH", seller=ME)
    shop.leave()
    assert shop.rows_of("select (select sum(sold) from listings), (select sum(sold) from slots), (select count(*) from checks)") == [(0, 1, 0)]
    assert noted(details(shop.store, 1)[1]) == [(ASKS, None)]


@pytest.mark.parametrize("before, after, hover, listed", [
    ("AB", "Ab", (2,), [(ASKS, None)]), ("AB", "Ab", (), [(ASKS, None)]),  # A alone
    ("ABBB", "AbBB", (2, 3), [(ASKS, None), (read(3), "slot 3"), (ASKS, None)]), ("ABB", "Abb", (), [(ASKS, None)])])
def test_a_piece_that_sold_during_the_visit_is_not_listed_for_sale_too(before, after, hover, listed):
    shop = Shop()
    shop.come(1, before, hover, stay=True)
    shop.see(after)
    shop.leave()
    assert shop.rows_of("select sold from listings where price = 66000 order by sold") == [(0,), (1,)]
    assert noted(details(shop.store, 1)[0]) == listed


def test_a_row_sold_long_ago_leaves_the_alike_ones_for_sale():
    assert noted(details(visits_of((1, "bBB")).store, 1)[0]) == [(ASKS, "2 rows")]


def test_the_visits_count_in_the_order_of_their_times():
    store = Store(":memory:")
    for day in (3, 1):  # a visit that a refused write kept back has a later number
        visited(store, "Seller D", day * DAY, ("Blue Avenger", 5, {"sold": True}))
    assert [one["time"] // DAY for one in store.sold("Blue Avenger")] == [1]


def test_sold_rows_are_those_of_the_listings_or_of_the_slots_whichever_are_more():
    shop = visits_of((1, "Abb"))
    shop.store._db.execute("delete from slots where slot = 3")  # as of a page that nobody looked at again
    assert sold_on(shop, 1) == [(ASKS, 2, 1)]
    assert [one["alike"] for one in shop.store.checked_listings("Blue Avenger") if one["sold"]] == [2]
    store = Store(":memory:")
    visited(store, "Seller D", DAY, ("Blue Avenger", 5, {"sold": True}), ("Blue Avenger", 5, {"sold": True, "count": 2}))
    assert [one["rows"] for one in store.sold("Blue Avenger")] == [2]


def test_a_seller_of_one_name_on_two_servers_is_two():
    shop = visits_of((1, "aB"), (2, "aB"))
    assert len(shop.store.sold("Blue Avenger")) == 1
    shop.store._db.execute("update visits set server = 'Other' where id = 2")
    assert [(one["server"], one["rows"]) for one in shop.store.sold("Blue Avenger")] == [("Other", 1), (None, 1)]


def test_a_sale_of_exactly_that_time_ago_counts():
    store = visits_of((1, "aB")).store
    assert len(store.sold("Blue Avenger", DAY)) == 1 and store.sold("Blue Avenger", DAY + 1) == []


def test_sold_rows_alike_on_two_pages_are_counted_together():
    assert sold_on(visits_of((1, "ABCDEF BGH"), (2, "AbCDEF bGH")), 2) == [(ASKS, 2, 2)]


# The rule by itself (`sold.sales`): each visit's sold rows, its checks as (whether sold, whether ended), its last slot, those read, whether all are certain

B = (66_000, 1)


def hovered(when, sold, ended=False, stats="S", left=0):
    return {(B, stats, left, when): (sold, ended)}


def said_of(*visits):
    """The sales of these visits: (which visit, when the check was read or None, how many rows)."""
    return [(at, piece and piece[3], rows) for at, _, piece, rows in sales([Seen(*v) for v in visits])]


@pytest.mark.parametrize("cleared, sales_seen", [
    ((8, 8, True), 2), ((8, 7, True), 1), ((0, 0, True), 1),  # read to its end; a row not read; from before slots were stored
    ((6, 6, True), 1), ((12, 12, True), 2),  # a full page: more can follow, unless no visit saw more
    ((2, 2, False), 1), ((8, 8, False), 1)])  # a page that is only likely (`7?`), when a certain slot past the first page has shown that there are three
def test_what_says_that_sold_rows_were_cleared(cleared, sales_seen):
    seen = ({B: 1}, {}, 8, 8, True)
    assert len(said_of(seen, ({}, {}, *cleared), seen)) == sales_seen


def test_a_last_page_that_is_only_likely_says_that_rows_were_cleared_while_nothing_shows_three_pages():
    one, likely, three = ({B: 1}, {}, 8, 8, False), ({}, {}, 8, 8, False), ({}, {}, 14, 14, True)
    assert len(said_of(one, likely, one)) == 2
    assert len(said_of(three, one, likely, one)) == 1 == len(said_of(one, likely, one, three))  # shown by a visit before, or after
    assert len(said_of(({B: 1}, {}, 12, 12, True), likely, one)) == 1  # its third page was not seen
    older = {B: 1}, {}, 0, 0, True  # from before slots were stored: nobody knows how long the list was
    assert len(said_of(older, likely, older)) == 1
    page = {}, {}, 4, 4, True  # one page, read to its end: the three pages of before are gone
    assert len(said_of(three, page, one, likely, one)) == 2 == len(said_of(one, likely, one, page, three))


def test_a_check_that_no_sale_known_can_be_is_a_sale_that_no_later_visit_counts_again():
    other = hovered(6, True, stats="other")
    assert said_of(({B: 1}, hovered(5, True)), ({B: 1}, other), ({B: 2},)) == [(0, 5, 1), (1, 6, 1)]
    assert said_of(({B: 1}, hovered(5, True)), ({B: 1}, other), ({B: 3},)) == [(0, 5, 1), (1, 6, 1), (2, None, 1)]
    cleared = {}, {}, 4, 4, True
    assert said_of(({B: 1}, hovered(5, True)), ({B: 1}, other), cleared, ({B: 1},)) == [(0, 5, 1), (1, 6, 1), (3, None, 1)]


def test_pieces_with_another_number_of_slots_left_are_two():
    assert said_of(({B: 1}, hovered(5, True)), ({B: 2}, hovered(6, True, left=5))) == [(0, 5, 1), (1, 6, 1)]
    assert said_of(({B: 1}, hovered(5, True)), ({B: 2}, hovered(6, True))) == [(0, 5, 1), (1, None, 1)]


def test_the_pieces_last_seen_for_sale_choose_their_sale_first():
    early, late = (lambda sold: hovered(1, sold, stats="early")), (lambda sold: hovered(2, sold, stats="late"))
    assert said_of(({}, early(False)), ({B: 1},), ({B: 1}, late(False)), ({B: 2},), ({B: 2}, early(True)), ({B: 2}, late(True))) == [(1, 1, 1), (3, 2, 1)]


def test_a_piece_takes_the_newest_sale_that_is_not_later_than_its_first_sight_as_sold():
    assert said_of(({B: 1},), ({B: 2},), ({B: 2}, hovered(5, True)), ({B: 3},)) == [(0, None, 1), (1, 5, 1), (3, None, 1)]
    assert said_of(({B: 1},), ({B: 2},), ({B: 2}, hovered(5, True)), ({B: 2}, hovered(6, True, stats="other"))) == [(0, 6, 1), (1, 5, 1)]


def test_after_a_whole_list_only_the_rows_seen_since_say_how_far_down_to_read():
    long, short = ({B: 1}, {}, 14, 14, True), ({B: 1}, {}, 6, 6, True)
    assert len(said_of(long, ({}, {}, 5, 5, True), short, ({}, {}, 6, 6, True), short)) == 3
    assert len(said_of(long, short, ({}, {}, 6, 6, True), short)) == 1


def test_after_a_visit_without_slots_a_full_page_does_not_say_that_the_row_was_cleared():
    one = ({B: 1}, {}, 0, 0, True)
    assert len(said_of(one, ({}, {}, 6, 6, True), one)) == 1 and len(said_of(one, ({}, {}, 5, 5, True), one)) == 2
    assert len(said_of(({}, {}, 0, 0, True), ({B: 1}, {}, 6, 6, True), ({}, {}, 6, 6, True), one)) == 2  # one that showed none sold says nothing


def test_a_piece_seen_for_sale_is_not_the_one_sold_before():
    one = {B: 1}
    assert said_of((one,), (one, hovered(5, False)), (one, hovered(5, True))) == [(0, None, 1), (2, 5, 1)]


def test_a_piece_seen_for_sale_takes_its_own_sale_before_one_hovered_when_sold():
    assert said_of(({B: 1},), ({B: 1}, hovered(5, False)), ({B: 2}, {**hovered(5, True), **hovered(3, True, stats="other")})) == [(0, 3, 1), (2, 5, 1)]


def test_a_check_that_ended_after_its_piece_sold_is_left_out():
    assert said_of(({B: 1}, hovered(5, True)), ({B: 1}, {**hovered(5, True, ended=True), **hovered(6, True, stats="other")})) == [(0, 6, 1)]


def test_the_same_piece_of_two_sellers_is_two_sales():
    shop = Shop()
    for seller in ("Seller D", "Seller E"):
        shop.come(1, "aB", seller=seller)
    assert [r["Seller"]["text"] for r in details(shop.store, 1)[1]] == ["Seller E", "Seller D"]
    assert len(shop.store.sold("Blue Avenger")) == 2 and shop.store.sold("Blue Avenger", 2 * DAY) == []


def test_what_the_store_says_of_a_sold_piece_has_nothing_of_the_page():
    shop = visits_of((1, "AB", (1,)), (2, "aB"))
    (one,) = shop.store.sold("Blue Avenger")
    assert (one.pop("check").stats, one.pop("each")) == (numbers(1), 65_000.0)
    assert one == {"visit": 2, "time": 2 * DAY, "seller": "Seller D", "title": "Made-up wares", "server": None, "channel": None, "map": "Free Market <1>", "own": False,
                   "price": 65_000, "per_bundle": 1, "rows": 1}


# The stats in "Shop open now"

def shop_rows(shop):
    """The name's note of each row of the open shop, on the page now."""
    return [r["cells"][0] if isinstance(r["cells"][0], str) else r["cells"][0].get("note") for r in shop.page()[2]["parts"][0]["rows"]]


def test_the_open_shop_shows_the_stats_of_each_checked_row_under_its_name():
    shop = visits_of((1, "ABB", (1, 3)))
    rows = [*letters("aBB."), row("Opal", 5)]
    for _ in range(2):
        shop.now = max(shop.now, 2 * DAY)
        drawing = replace(shop.picture(rows), picture_time=shop.now)
        list(shop.analyzer.rows(drawing, {}))
        shop.now += 0.25
    assert shop_rows(shop) == [read(1), ASKS, read(3), "Not read", None]  # sold since; taken over from the day before


def test_a_row_whose_check_ended_is_not_checked_in_the_open_shop():
    shop, seen = Shop(), []
    shop.come(1, "AB", True, stay=True)
    for text in ("AB", "AC", "AB"):
        list(shop.analyzer.rows(replace(shop.picture(letters(text)), picture_time=shop.now), {}))
        shop.now += 0.25
        seen.append(shop_rows(shop))
    assert seen == [[read(1), read(2)], [read(1), ASKS], [read(1), ASKS]]
    ended = next(c for c in shop.checks if c.ended is not None)
    shop.analyzer.visits.open.checks.add(replace(ended, ended=None, spot=None, stats=numbers(9), read=shop.now))  # hovered again on a page not known
    list(shop.analyzer.rows(replace(shop.picture(letters("AB")), picture_time=shop.now), {}))
    assert shop_rows(shop) == [read(1), read(9)]


def test_each_of_two_alike_rows_of_the_open_shop_shows_its_own_stats():
    shop = Shop()
    shop.come(1, "BB", True, stay=True)
    list(shop.analyzer.rows(replace(shop.picture(letters("BB")), picture_time=shop.now), {}))
    assert shop_rows(shop) == [read(1), read(2)]


def test_a_check_that_counts_for_no_row_is_not_shown_in_the_open_shop():
    """A sold piece that went and an alike one in its place, and a hover of which nobody knows on which of two rows it was."""
    def look(shop, text, **given):
        list(shop.analyzer.rows(replace(shop.picture(letters(text), **given), picture_time=shop.now), {}))
        shop.now += 0.25
        return shop_rows(shop)

    shop = Shop()
    shop.come(1, "aB", (1,), stay=True)
    assert [look(shop, text)[0] for text in ("aB", "CB", "aB")] == [read(1), ASKS, ASKS]
    shop = Shop()
    shop.now = DAY
    shop.hover(letters("ABB"), pointed(1, 10, stats=numbers(2)), bar=(None, None, None))
    assert len(shop.checks) == 1 and look(shop, "ABB") == [ASKS] * 3
    assert look(shop, "ABC") == [ASKS, read(2), ASKS]  # now there is one such row


@pytest.mark.parametrize("stats, slots, words", [
    ((("DEX", 9, 3), ("LUK", 10, 10)), 0, "DEX 9 (+3), LUK 10 (+10), 0 slots left"), ((("DEX", 4, -2), ("MaxMP", 5, 0)), 1, "DEX 4 (-2), MaxMP 5, 1 slot left"),
    ((), 7, "7 slots left"), ((("x" * 900, 1, 0),), 7, "x" * (paging.STATS - 1) + "…, 7 slots left")])
def test_stats_in_words(stats, slots, words):
    assert paging.stats_words(Check("Blue Avenger", None, 5, 1, stats, slots, None, None, None, 1.0)) == words


# How much a page holds (criterion 20)

TEN_STATS = tuple((name, 999, 99) for name in ("STR", "DEX", "INT", "LUK", "Weapon Def.", "Magic Def.", "Accuracy", "Evasion", "Speed", "Jump"))  # as many as an item has


def full_page(monkeypatch, letters_each, shops=15):
    """Three items open, each listed and sold in so many shops, with texts of that many letters everywhere and the most stats."""
    monkeypatch.setattr(prices, "needs_hover", lambda name: True)
    store, called = Store(":memory:"), ["\U0001F600" * (min(letters_each, paging.NAME) - 4) + f"{n:04}" for n in range(30)]
    for v in range(shops):
        rows = [Row(name, None, "Equip", 9_000_000 + v, 7, 100, sold) for name in called for sold in (False, True)]
        visit = Visit("W" * letters_each + str(v), "W" * letters_each, None, 20, "W" * letters_each, NOW - 60 - v, NOW - 60 - v, Counter(rows))
        for n, one in enumerate(rows):
            visit.checks.add(Check(one.name, None, one.price, 7, TEN_STATS, 10, 7, None, None, NOW - 60 - v + n / 1000, one.sold, spot=("top", n)))
        store.write(visit, True, [], {(name, (9_000_000 + v) / 7): 1e9 for name in called})
    page = Page(store, Clock())
    shop_rows = [{**on_sale(name, 2**52 + n, 2**52 - n, 2**52 - n, per_bundle=7), "check": Check(name, None, 5, 1, TEN_STATS, 10, 7, None, None, 1.0)} for n, name in enumerate(called[:6])]
    given = ("x" * 900,) * 3, -10, 10, open_shop(*shop_rows, seller="W" * letters_each, title="W" * letters_each), "y" * 900
    page.search(called[0])
    clicks = list(actions_of(page.parts(*given))["click"])
    for start in ("shop ", "new "):
        page.unfold(next(k for k in clicks if k.startswith(start)))
    return page, given


OVERLAY = [Text(10, 10 + n, "W" * 60, "#000000", 10) for n in range(12)]  # the labels of six rows and a verdict's lines
PANEL = [PanelRow("W" * 160)] * 6  # its counts, the most problems, the shop and the verdict


@pytest.mark.parametrize("letters_each, lines", [(12, (10, 5)), (24, (5, 5)), (60, (3, 3))])
def test_the_page_takes_fewer_lines_until_the_host_accepts_it(letters_each, lines, monkeypatch):
    page, given = full_page(monkeypatch, letters_each)
    parts = drawn(page, *given)
    tables = [t for t in _tables(parts) if t["columns"][0] in ("Seller", "Price, each")]
    assert sorted((len(t["rows"]) for t in tables), reverse=True) == [lines[0]] * 2 + [lines[1]] * 4
    for table in tables:
        assert table["title"] == (f"Listed now, the {len(table['rows'])} cheapest" if table["columns"][0] == "Seller" else f"{SOLD_TITLE}, the {len(table['rows'])} newest")
    last = [t for t in _tables([p for p in parts if p.get("title") == "Newest listings"]) if t["columns"][0] == "Seller"]
    assert [len(t["rows"]) for t in last] == [lines[0]]  # the item opened last
    message = {"type": "draw", "shapes": [shape_message(one) for one in OVERLAY], "panel": [one.message() for one in PANEL], "web_panel": parts, "data": None}
    Drawing.of(json.loads(json.dumps(message)))


def test_the_item_opened_last_keeps_more_lines_when_they_are_cut(monkeypatch):
    monkeypatch.setattr(paging, "LINES", ((10, 5), (5, 2), (3, 3)))
    page, given = full_page(monkeypatch, 24)
    tables = [t for t in _tables(drawn(page, *given)) if t["columns"][0] in ("Seller", "Price, each")]
    assert sorted((len(t["rows"]) for t in tables), reverse=True) == [5] * 2 + [2] * 4


def test_a_page_that_takes_fewer_lines_reads_the_records_once(monkeypatch):
    page, given = full_page(monkeypatch, 60)
    real, asked = prices.item, []
    monkeypatch.setattr(prices, "item", lambda store, name, now: asked.append(name) or real(store, name, now))
    page.store.changes += 1
    assert max(len(t["rows"]) for t in _tables(drawn(page, *given)) if t["columns"][0] == "Seller") == LINES[-1][0]
    assert len(asked) == 3  # the three items that are open


def test_a_page_that_takes_fewer_lines_is_not_built_again_with_nothing_changed(monkeypatch):
    page, given = full_page(monkeypatch, 60)
    first = drawn(page, *given)
    monkeypatch.setattr(prices, "item", lambda *_: 1 / 0)
    for _ in range(3):
        assert drawn(page, *given) == first


def test_the_item_searched_last_has_the_more_lines(monkeypatch):
    page, given = full_page(monkeypatch, 12)
    page.search(page.asked)
    tables = [len(t["rows"]) for p in drawn(page, *given) for t in _tables([p]) if t["columns"][0] == "Seller"]
    assert sorted(tables) == [5, 5, 10] and page.last == ""


# In the plugin

def test_the_plugin_sends_the_page_beside_its_panel(monkeypatch):
    game = Game(now=NOW)
    three_shops(game.store)
    monkeypatch.setattr(main, "analyzer", game.analyzer)
    monkeypatch.setattr(main.plugin, "settings", {"good_deal_percent": 0, "bad_deal_percent": 0})
    game.analyzer.notice = "scans.sqlite3 could not be read, so a new one was begun"
    game.analyzer._refused = (NOW, "database is locked")
    message = main.plugin.drawing(game.state(None))
    Drawing.of(json.loads(json.dumps(message)))
    problems = [p["value"]["text"] for p in message["web_panel"][1]["pairs"][2:]]
    assert problems == [r["parts"][0]["text"] for r in message["panel"][1:]] and len(problems) == 3
    assert [p["type"] for p in message["web_panel"]] == ["input", "pairs", "section", "section", "section"]


def test_a_search_a_click_and_a_page_reach_the_page_through_the_plugin(monkeypatch):
    import io

    game = Game(now=NOW)
    three_shops(game.store)
    visited(game.store, "Seller E", NOW - 9 * DAY, *[(f"Thing {n}", 5) for n in range(NEWEST)])
    monkeypatch.setattr(main, "analyzer", game.analyzer)
    monkeypatch.setattr(main.plugin, "_out", io.StringIO())
    monkeypatch.setattr(main.plugin, "_state", game.state(shop([row("Opal", 900)], "Seller D")))
    sent = lambda: json.loads(main.plugin._out.getvalue().splitlines()[-1])["web_panel"]  # noqa: E731
    main.plugin.receive({"type": "page", "id": "none", "offset": 0})  # any message: the plugin draws, and knows what can be typed and clicked
    main.plugin.receive({"type": "input", "id": "search", "text": "Opal"})
    assert sent()[3]["title"] == "Opal"
    main.plugin.receive({"type": "click", "id": "all items"})
    main.plugin.receive({"type": "click", "id": "item 1 Opal"})
    assert items_of(sent())["rows"][0]["detail"][0]["type"] == "table"
    main.plugin.receive({"type": "page", "id": "newest", "offset": 5})
    assert next(t for t in of("table", sent()) if t.get("id") == "newest")["offset"] == 5
    game.now += WRITE_EVERY  # the open shop is written again: what was opened stays
    main.plugin.receive({"type": "click", "id": "kind all"})
    assert items_of(sent())["rows"][0]["detail"][0]["type"] == "table"


def test_no_name_goes_to_the_log(capsys):
    page, _, _ = shown()
    page.search("Opal")
    drawn(page)
    assert capsys.readouterr() == ("", "")


# The drawings the web library's test draws in a browser (plan step 6: web/library/test/pages/market-page.test.tsx)

DRAWINGS = Path(__file__).with_name("data") / "market-page.json"  # written by `python tests/test_market_page.py`


def page_drawings():
    """The page's parts over a few things that happen one after another: {what happens: the parts}."""
    page, store, _ = shown()
    found, shop_open = {}, ((), -10, 10, open_shop(*SIX_ROWS))
    found["no shop"] = drawn(page)
    found["a shop opens"] = drawn(page, *shop_open)
    actions_of(page.parts(*shop_open))["click"]["shop 1 Opal"]()
    found["its first row is clicked"] = drawn(page, *shop_open)
    actions_of(page.parts(*shop_open))["click"]["item 1 Meat"]()
    found["an item of the list is clicked"] = drawn(page, *shop_open)
    visited(store, "Seller E", NOW - 30, ("Meat", 40), ("Black Opal", 77), ("Opal", 990))
    found["another shop is recorded"] = drawn(page, *shop_open, "Blue Avenger: a verdict in words.")
    found["the shop closes"] = drawn(page)
    found["the player's own shop"] = drawn(page, (), -10, 10, open_shop(*SIX_ROWS, on_sale("<b>Bold</b>", 5), own=True, title="<i>Mine</i>"))
    return found


def test_the_drawings_kept_for_the_browser_s_test_are_today_s():
    assert json.loads(DRAWINGS.read_text(encoding="utf-8")) == json.loads(json.dumps(page_drawings())), "run `python tests/test_market_page.py`"


if __name__ == "__main__":
    DRAWINGS.write_text("{\n" + ",\n".join(f"{json.dumps(what)}: {json.dumps(parts, ensure_ascii=False)}" for what, parts in page_drawings().items()) + "\n}\n",
                        encoding="utf-8")
