"""The Market Analyzer's web page as UI parts (work item 2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-
and-listings). Every seller, title and price here is invented, never a real player's."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from leafpeek.host import ui_parts as checks
from leafpeek.host.plugins import Drawing
from leafpeek.plugin import actions_of
from leafpeek.plugins.market_analyzer import main, prices
from leafpeek.plugins.market_analyzer import page as paging
from leafpeek.plugins.market_analyzer.page import ITEMS as ON_A_PAGE
from leafpeek.plugins.market_analyzer.page import KEPT, NEWEST, OPENING, RETRY, SHOPS, Page
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import WRITE_EVERY, Row, Sale, Visit
from leafpeek.tables import items
from test_market_analyzer import Game, row, shop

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
    assert table["columns"] == ["Item", "Usual price", "Lowest now", "7 days", "Listed", "Sold", "Last seen"]
    assert (table["total"], table["offset"]) == (5, 0) and names(table) == ["Opal", "Meat", "Garnet", "Stone Golem Hat", "Topaz"]
    opal, meat, *_, topaz = [r["cells"] for r in table["rows"]]
    assert opal[0] == {"text": "Opal", "item": 7, "note": "Etc"} and opal[1] == {"price": 1000} and opal[2] == {"price": 900}
    assert opal[3] == {"text": "The middle price of each day", "spark": [1000, 1200, 900], "note": "↓ 10%"}  # neutral: up is not bad
    assert opal[4:] == [{"number": 4}, {"number": 1}, {"time": NOW - 3600, "time_form": "age"}]
    assert meat[1:4] == [{"text": "–"}, {"number": 45.82, "decimals": 2}, {"text": "–"}]  # too few shops; below 100 with its decimals; one day
    assert topaz[0]["item"] == "Topaz"  # no ID recorded: by its name


def test_the_usual_price_of_equipment_is_about():
    page, store, _ = shown()
    for n in range(3):
        visited(store, f"Shop {n}", NOW - 60, ("Stone Golem Hat", 4_000_000, {"category": "Equip"}))
    hat = next(r["cells"] for r in items_of(drawn(page))["rows"] if r["cells"][0]["text"] == "Stone Golem Hat")
    assert hat[1] == {"price": 4_000_000, "approx": True} and hat[2] == {"price": 4_000_000}


def test_a_search_for_a_whole_name_gives_the_item_in_full():
    """Criterion 5: the figures are `prices.item`'s, and its listings stand cheapest first."""
    page, store, _ = shown()
    page.search("  opal ")
    parts = drawn(page)
    found = prices.item(store, "Opal", NOW)
    summary, cells = found["summary"], figures(parts)
    assert parts[0]["value"] == "opal" and parts[3]["title"] == "Opal"
    assert cells["Item"] == {"text": "Opal", "item": 7, "note": "Etc"}
    assert cells["Usual price"] == {"price": summary["usual"], "note": "listed by 3 shops"} == {"price": 1000, "note": "listed by 3 shops"}
    assert (cells["Lowest now"], cells["Highest now"]) == ({"price": 900}, {"price": 1200})
    assert cells["Average listed"]["price"] == summary["average_listed"] and cells["Average sold"] == {"price": 1100}
    assert (cells["Listed"], cells["Sold"]) == ({"number": summary["listings"]}, {"number": summary["sold"]}) == ({"number": 4}, {"number": 1})
    assert cells["Your last price"] == {"text": "–", "note": "not seen in your shop"}
    listings = next(t for t in of("table", parts) if t["columns"][0] == "Seller")
    assert listings["title"] == "Listed now, cheapest first" and listings["sort"] == {"column": 1}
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
    assert [(r["name"], r["value"]) for r in chart["references"]] == [("Highest 1.20K", 1200), ("Usual 1.00K", 1000), ("Lowest 900", 900)]
    assert [(r["text"], r["seconds"]) for r in chart["ranges"]] == [("Week", 7 * DAY), ("3 days", 3 * DAY), ("24 h", DAY)]
    assert chart["end"] == NOW and chart["clip"] == {"low": 105, "high": 10_500} and chart["kind"] == "price"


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
    assert figures(parts)["Usual price"]["approx"] is True and "mix clean and scrolled" in json.dumps(of("row", parts))
    deals = [r["cells"][2] for t in of("table", parts) if t["columns"][0] == "Seller" for r in t["rows"]]
    assert len(deals) == 4 and all(set(d) == {"text", "chip"} for d in deals) and deals[0]["text"].startswith("-")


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
    ([("Opal", 1050, {"category": "Equip"})], 60, {"text": "–", "note": "not for equipment"})])
def test_the_player_s_last_price(rows, age, cell):
    page, store, _ = shown()
    visited(store, "Hero A", NOW - age, *rows, own=True)
    page.search("Opal")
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
    [table] = [t for t in _tables(drawn(page, *given)) if "Against usual" in t["columns"]]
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
    for n in range(SHOPS):
        visited(store, f"Shop {n}", NOW - 60, ("Topaz", 100 + n))
    page.search("Topaz")
    table = next(t for t in of("table", drawn(page)) if t["columns"][0] == "Seller")
    assert table["title"] == f"Listed now, the {SHOPS} cheapest" and [r["cells"][1]["price"] for r in table["rows"]] == [50, *range(100, 100 + SHOPS - 1)]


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

def on_sale(name, price, market=None, why=None, **more):
    """A row of the open shop, as the plugin gives it to the page. `market` is its market value, and `why` why it has none."""
    given = {"id": None, "category": "Etc", "per_bundle": 1, "count": 1, "sold": False, **more}
    return {"row": Row(name, given["id"], given["category"], price, given["per_bundle"], given["count"], given["sold"]),
            "market": None if market is None else prices.Usual(market, "listed by 8 shops"), "why": why or (None if market else "few")}


def open_shop(*rows, **given):
    return {"open": True, "why": None, "seller": "Larkmoor", "title": "Scrolls and bits", "own": False, "days": 7, "rows": list(rows), **given}


SIX_ROWS = [on_sale("Opal", 880, 1000, id=7), on_sale("Topaz", 60, 50), on_sale("Garnet", 60, 60, sold=True), on_sale("Stone Golem Hat", 5_000_000, why="stats", category="Equip", id=9),
            on_sale("Meat", 6200, per_bundle=100), None]


def shop_of(parts):
    """The section "Shop open now": its table, and the words of the lines under it."""
    section = parts[2]
    return section["parts"][0], [p["pieces"][0]["text"] for p in section["parts"][1:]]


def test_the_open_shop_shows_each_kind_of_row():
    """Criterion 6."""
    page, _, _ = shown()
    parts = drawn(page, (), -10, 10, open_shop(*SIX_ROWS))
    table, lines = shop_of(parts)
    assert parts[2]["title"] == "Larkmoor's shop · Scrolls and bits" and "tone" not in parts[2]
    assert table["columns"] == ["Item", "Deal", "Recorded", "Market value"]
    assert [r["cells"] for r in table["rows"]] == [
        [{"text": "Opal", "item": 7}, {"text": "-12%", "tone": "good", "strength": 3, "mark": "down", "chip": True}, {"price": 880},
         {"price": 1000, "note": "listed by 8 shops"}],
        [{"text": "Topaz", "item": "Topaz"}, {"text": "+20%", "tone": "bad", "strength": 3, "mark": "up", "chip": True}, {"price": 60}, {"price": 50, "note": "listed by 8 shops"}],
        [{"text": "Garnet", "item": "Garnet"}, {"text": "SOLD", "tone": "info", "chip": True}, {"price": 60}, {"price": 60, "note": "listed by 8 shops"}],
        [{"text": "Stone Golem Hat", "item": 9}, "–", {"price": 5_000_000}, {"text": "–", "note": "depends on its stats"}],
        [{"text": "Meat", "item": "Meat"}, "–", {"price": 62, "note": "100 for 6,200"}, {"text": "–", "note": "too few prices yet"}],
        ["Not read", "–", "–", "–"]]
    assert table["rows"][5] == {"cells": ["Not read", "–", "–", "–"], "tone": "unknown"}  # nothing to open
    assert lines == ["Prices are for one item. Market value: the last 7 days, without this shop's own prices."]


def test_a_name_of_several_items_has_no_market_value_in_the_open_shop():
    page, _, _ = shown()
    table, lines = shop_of(drawn(page, (), -10, 10, open_shop(on_sale("Leaf", 5, why="several", category=""), days=1)))
    assert table["rows"][0]["cells"][1:] == ["–", {"price": 5}, {"text": "–", "note": "several items have this name"}]
    assert lines == ["Prices are for one item. Market value: the last day, without this shop's own prices."]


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
    rows = [on_sale(name, 2**52 + n, 2**52 - n, per_bundle=7, sold=n == 5) for n, name in enumerate(called[:6])]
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
    assert 16_000 < most.letters < 18_000 and most.entries < 700 and most.points < 1_500 and most.ids < 60, most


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
    assert len(rows) == 5 and rows["Opal"][1:] == ["–"] * 6 and rows["Garnet"][2] == {"price": 60}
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
