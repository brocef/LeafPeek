"""The Market Analyzer, with made-up shops: every seller and title here is invented, never a real player's."""

from __future__ import annotations

import io
import json
import sqlite3
from collections import Counter

import pytest

from leafpeek.plugin import Area, Box, State, Text, Value
from leafpeek.plugins.market_analyzer import main, prices
from leafpeek.plugins.market_analyzer.main import Analyzer
from leafpeek.plugins.market_analyzer.store import SCHEMA as STORE_SCHEMA
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.builtin.player_shop import ROWS, SCROLL_END
from leafpeek.plugins.market_analyzer.visits import GONE, IN_PLACE, JOIN, LONGEST, OTHERWISE, SAME, Row, Visits, change, compare, confirmed
from on_overlay import on_display

DAY = prices.DAY


def row(name, price, count=1, per_bundle=1, sold=False, category="Etc", place=(0, 0, 200, 36)):
    return {"name": name, "id": None, "category": category, "count": count, "per_bundle": per_bundle, "price": price, "sold": sold, "place": list(place)}


WHOLE = {"first_row_visible": True, "last_row_visible": True, "scroll_position": 0}  # the scroll bar of a list in sight whole, as the reader gives it


def shop(rows, seller="Seller A", title="Made-up wares", top=True, bottom=None):
    """`top` is whether the list's first row is shown (`first_row_visible`), `bottom` its last one, None where the scroll bar does not read. With only `top` given
    it is as in the game: fewer rows than a page has are the whole list, and else there is more below; without the first row it is a page between."""
    if bottom is None and top:
        bottom = len(rows) < ROWS
    value = {"title": title, "seller": seller, "rows": rows}
    if top is not None:
        value["first_row_visible"] = top
    if top is not None or bottom is not None:
        value["last_row_visible"] = bool(bottom)
        value["scroll_position"] = None if top and bottom else 0 if top else SCROLL_END if bottom else SCROLL_END // 2
    return value


REST = [row(f"Quartz {k}", 50 + k) for k in range(6)]  # what fills a first page that has another page after it
RESTS = [(f"Quartz {k}", 1, 0) for k in range(6)]


class Game:
    """Shows shops to an analyzer, picture by picture, on a clock of its own."""

    def __init__(self, store=None, now=1_000_000.0):
        self.now = now
        self.analyzer = Analyzer(clock=lambda: self.now)
        self.analyzer.open(store or Store(":memory:"))
        self.area = Area(100, 50, 300, 400, "", 1)

    def state(self, value, map_name="Free Market <1>", channel=None, player=None, bar_shown=True):
        """`player` is the character's name as the status bar offers it with I and l taken as one letter
        (`character_name_folded`); `bar_shown` False is the status bar hidden, its last name still known."""
        values = {"map": Value({"street": "Hidden Street", "name": map_name, "id": None}, self.now, True)}
        if channel is not None:
            values["channel"] = Value(channel, self.now, True)
        if player is not None:
            values["character_name_folded"] = Value(player, self.now, bar_shown)
        if value is not None:
            values["player_shop"] = Value(value, self.now, True)
        return State(self.now, values, {"player_shop": self.area} if value is not None else {})

    def show(self, value, seconds=0.5, settings=None, shown=None, **context):
        """`settings` are the plugin's, as the player set them; none given is every default. `shown`: the groups that the display hides or shows."""
        drawn = on_display(self.analyzer.rows(self.state(value, **context), settings or {}), **(shown or {}))
        self.now += seconds
        return drawn

    def visit(self, *pictures, seller="Seller A", wait=GONE + 1):
        for rows in pictures:  # each page in two pictures: what one alone shows is no sale
            self.show(shop(rows, seller), 0.25)
            self.show(shop(rows, seller), 0.25)
        self.show(None, wait)
        self.show(None)

    @property
    def store(self):
        return self.analyzer.store

    def page(self, settings=None):
        """The parts of the web page as they are sent: the search, the figures of the whole, the open shop, the items and the newest listings."""
        return [part.message() for part in self.analyzer.web_panel(settings or {})]

    def searched(self, name):
        """A search on the page: (the title of what it found, {column: cell} of the item in full or None, the page's tables under their first two columns)."""
        self.analyzer.page.search(name)
        section = self.page()[4]
        tables = {tuple(part["columns"][:2]): part for part in section["parts"] if part["type"] == "table"}
        full = next((t for t in tables.values() if "Highest now" in t["columns"]), None)
        return section["title"], full and dict(zip(full["columns"], full["rows"][0]["cells"])), tables


def test_a_visit_seen_while_scrolling_is_one_visit_with_each_row_once():
    game = Game()
    a, b, c, d = row("Opal", 800, 5), row("Garnet", 900, 3), row("Topaz", 700, 2), row("Opal", 800, 5)
    game.visit([a, b, None], [b, c, None], [c, d, a])  # Opal twice in one picture: two stacks
    assert game.store.counts() == (1, 4)
    listed = {(r["name"], r["rows"]) for r in game.store.listings()}
    assert listed == {("Opal", 2), ("Garnet", 1), ("Topaz", 1)}


def test_another_seller_s_shop_ends_the_visit_at_once():
    game = Game()
    game.show(shop([row("Opal", 800)], "Seller A"))
    game.show(shop([row("Opal", 750)], "Seller B"))
    assert [v.seller for v in [game.analyzer.visits.open]] == ["Seller B"]
    assert game.store._db.execute("select seller, finished from visits order by id").fetchall() == [("Seller A", 1), ("Seller B", 0)]


def test_sales_against_the_shop_s_previous_visit():
    before = {Row("Opal", None, "Etc", 800, 1, 5, False): 1, Row("Garnet", None, "Etc", 900, 1, 4, False): 2, Row("Topaz", None, "Etc", 100, 1, 0, True): 1,
              Row("Ruby", None, "Etc", 50, 10, 1, False): 2}
    now = {Row("Opal", None, "Etc", 800, 1, 2, False): 1,  # 3 sold
           Row("Garnet", None, "Etc", 900, 1, 4, False): 1, Row("Garnet", None, "Etc", 900, 1, 1, False): 1,  # two stacks: 8 down to 5
           Row("Topaz", None, "Etc", 100, 1, 0, True): 1,  # already sold before
           Row("Ruby", None, "Etc", 50, 10, 1, True): 2}  # two rows seen for sale before, now shown sold, 10 each
    from collections import Counter
    sales, was = compare(Counter(before), Counter(now))
    assert {(s.name, s.each, s.items) for s in sales} == {("Opal", 800, 3), ("Garnet", 900, 3), ("Ruby", 5, 20)}
    assert was == {}


def test_a_changed_price_is_no_sale_and_keeps_the_old_price():
    from collections import Counter
    sales, was = compare(Counter({Row("Opal", None, "Etc", 850, 1, 5, False): 1}), Counter({Row("Opal", None, "Etc", 800, 1, 2, False): 1}))
    assert sales == [] and was == {("Opal", 800.0): 850.0}


def test_sales_are_found_between_two_visits_of_the_same_shop():
    game = Game()
    game.visit([row("Opal", 800, 5), row("Garnet", 900, 1)], wait=JOIN + 1)
    game.visit([row("Opal", 800, 2), row("Garnet", 900, 0, sold=True)])
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(800, 3)]
    assert [(s["each"], s["items"]) for s in game.store.sales("Garnet")] == [(900, 1)]


def test_a_shop_kept_open_for_a_minute_is_one_visit_record():
    game = Game()
    for _ in range(120):
        game.show(shop([row("Opal", 800, 5)]))
    assert game.store.counts() == (1, 1) and game.store.changes == 6  # rewritten every 10 seconds
    game.visit([row("Opal", 800, 5)])
    assert game.store.counts() == (1, 1)


SELLERS, ITEMS = ("Seller", "Price, each"), ("Item", "Sold")  # the page's tables of who lists an item now, and of the items


def listed(store, seller, name, each, when, count=1):
    from leafpeek.plugins.market_analyzer.visits import Visit
    from collections import Counter
    visit = Visit(seller, "t", None, None, None, when, when, Counter({Row(name, None, "Etc", each, 1, count, False): 1}))
    store.write(visit, True, [], {})


def traded(store, seller, name, each, when):
    """A shop that has an item for sale and was noticed to sell one, at the same price: three such shops make both of its market values, so that a
    test that is not about the difference has a percent, and in the own shop both values."""
    from leafpeek.plugins.market_analyzer.visits import Sale, Visit
    visit = Visit(seller, "t", None, None, None, when, when, Counter({Row(name, None, "Etc", each, 1, 1, False): 1}))
    store.write(visit, True, [Sale(name, None, "Etc", each, 1)], {})


def sold(store, seller, name, each, when):
    from leafpeek.plugins.market_analyzer.visits import Sale, Visit
    from collections import Counter
    visit = Visit(seller, "t", None, None, None, when, when, Counter())
    store.write(visit, True, [Sale(name, None, "Etc", each, 1)], {})


NOW = 10_000_000.0


def test_the_listed_value_comes_from_listings_of_three_shops_and_leaves_out_jokes():
    store = Store(":memory:")
    listed(store, "Seller A", "Opal", 800, NOW - 100)
    listed(store, "Seller B", "Opal", 900, NOW - 100)
    assert prices.values(store, "Opal", NOW).listed is None  # two shops are too few
    listed(store, "Seller C", "Opal", 850, NOW - 100)
    listed(store, "Seller D", "Opal", 85_000, NOW - 100)  # a joke price
    assert prices.values(store, "Opal", NOW).listed == prices.MarketValue(850, "listed by 4 shops")
    assert prices.values(store, "Opal", NOW, leave_out="Seller C").listed.price == 850  # 800, 900 and the joke left out
    listed(store, "Seller A", "Opal", 700, NOW - 50)  # its newer listing counts, not the older
    assert prices.values(store, "Opal", NOW, leave_out="Seller B").listed.price == 775  # 700 and 850; the older 800 would give 825
    assert prices.values(store, "Opal", NOW + 8 * DAY).listed is None  # older than a week


def test_the_clean_price_is_the_lower_quartile_of_the_shops_newest_listings():
    """The scrolled-item price item, criterion 7: clean listings at 11,000, 12,000 and 13,000 beside scrolled ones at 500,000
    and 2,000,000 give 12,000 (position 1 of 5, leaving out the single lowest); no ten-times rule."""
    store = Store(":memory:")
    for seller, each in (("Seller A", 11_000), ("Seller B", 12_000), ("Seller C", 13_000), ("Seller D", 500_000), ("Seller E", 2_000_000)):
        listed(store, seller, "Blue Avenger", each, NOW - 100)
    assert prices.low(store, "Blue Avenger", NOW) == prices.MarketValue(12_000, "lowest quarter of 5 shops")
    assert prices.low(store, "Blue Avenger", NOW, leave_out="Seller A") == prices.MarketValue(12_000, "lowest quarter of 4 shops")  # the lowest of 4
    assert prices.low(store, "Blue Avenger", NOW, leave_out="Seller B").price == 11_000
    three = Store(":memory:")
    for seller, each in (("Seller A", 500_000), ("Seller B", 11_000), ("Seller C", 2_000_000)):
        listed(three, seller, "Blue Avenger", each, NOW - 100)
    assert prices.low(three, "Blue Avenger", NOW).price == 11_000  # 3 shops give their lowest
    assert prices.low(three, "Blue Avenger", NOW, leave_out="Seller C") is None  # 2 shops are too few
    listed(three, "Seller B", "Blue Avenger", 600_000, NOW - 50)  # its newer listing counts, not the older
    assert prices.low(three, "Blue Avenger", NOW).price == 500_000
    assert prices.low(three, "Blue Avenger", NOW + 8 * DAY) is None  # older than the look-back


def test_ten_sales_of_one_shop_make_no_sold_value_and_never_change_the_listed_one():
    """There was one value before, and 10 sales, in whatever shops, took the place of what 3 shops ask."""
    store = Store(":memory:")
    for n in range(3):
        listed(store, f"Seller {n}", "Opal", 2000, NOW - 100)
    asked = prices.MarketValue(2000, "listed by 3 shops")
    for n in range(10):
        sold(store, "Seller X", "Opal", 700 + n, NOW - 2 * DAY)
    assert prices.values(store, "Opal", NOW) == (None, asked)
    for n in range(10):
        sold(store, "Seller Y", "Opal", 600, NOW - 100)
    sold(store, "Seller Z", "Opal", 60_000_000, NOW - 50)  # a joke, though its shop is the third
    assert prices.values(store, "Opal", NOW) == (prices.MarketValue(652.25, "sold in 3 shops", "sold", NOW - 50), asked)  # between 704.5 and 600


def test_rows_with_a_sold_value_get_a_percent_and_others_do_not():
    game = Game(now=NOW)
    for seller, each in (("Seller A", 1000), ("Seller B", 1000), ("Seller C", 1000)):
        traded(game.store, seller, "Opal", each, NOW - 100)
        traded(game.store, seller, "Zard", each, NOW - 100)
        listed(game.store, seller, "Garnet", each, NOW - 100)
    rows = [row("Opal", 770, place=(10, 20, 200, 36)), row("Opal", 1200, place=(10, 60, 200, 36)), row("Garnet", 1, place=(10, 100, 200, 36)),
            row("Zard", 10, category="Equip", place=(10, 140, 200, 36))]
    drawn = game.show(shop(rows, "Seller D"))
    assert [d for d in drawn if isinstance(d, Box)] == []
    assert [d.text for d in drawn if isinstance(d, Text)] == ["-23%", "+20%", "-"]  # Garnet's sign for too few sales; the equipment's mark has no room here


def test_the_file_store_keeps_everything_and_the_memory_store_does_not(tmp_path):
    game = Game(Store(tmp_path / "scans.sqlite3"))
    game.visit([row("Opal", 800, 5)])
    game.analyzer.close()
    again = Store(tmp_path / "scans.sqlite3")
    assert again.counts() == (1, 1) and Store(":memory:").counts() == (0, 0)


def test_a_shop_still_open_at_the_end_is_written_as_ended(tmp_path):
    game = Game(Store(tmp_path / "scans.sqlite3"))
    game.show(shop([row("Opal", 800, 5)]))
    game.analyzer.close()
    assert Store(tmp_path / "scans.sqlite3")._db.execute("select finished from visits").fetchall() == [(1,)]


def test_a_search_gives_the_item_matches_or_nothing():
    game = Game(now=NOW)
    for seller in ("Seller A", "Seller B", "Seller C"):
        listed(game.store, seller, "Opal", 800, NOW - 100, count=4)
    listed(game.store, "Seller A", "Blue Potion", 200, NOW - 100)
    assert game.page()[4]["title"] == "Items recorded"
    title, found, tables = game.searched("opal")
    assert title == "Opal" and found["Listed"]["price"] == 800 and found["Seen listed"] == {"number": 3}
    assert [r["cells"][0]["text"] for r in tables[SELLERS]["rows"]] == ["Seller A", "Seller B", "Seller C"]
    assert tables[SELLERS]["rows"][0]["cells"][2] == "–"  # none was seen sold
    (chart,) = [part for part in game.page()[4]["parts"] if part["type"] == "chart"]
    assert len(chart["series"][0]["points"]) == 3
    title, found, tables = game.searched("o")
    assert found is None and {r["cells"][0]["text"] for r in tables[ITEMS]["rows"]} == {"Blue Potion", "Opal"}
    title, found, tables = game.searched("Nothing Like It")
    assert found is None and tables[ITEMS]["rows"] == [] and tables[ITEMS]["empty"] == "Nothing recorded is called “Nothing Like It”."


def test_the_page_stays_small_and_is_built_only_when_something_changed(monkeypatch):
    game = Game(now=NOW)
    store = game.store
    with store._db:
        store._db.executemany("insert into visits values (?, ?, null, null, null, 't', ?, ?, 1, null, null)", [(n, f"Seller {n}", NOW - n, NOW - n) for n in range(1, 20_001)])
        store._db.executemany("insert into listings values (?, 'Opal', null, 'Etc', ?, 1, 1, 0, 1, null)", [(n, 700 + n % 300) for n in range(1, 20_001)])
        store._db.executemany("insert into listings values (1, ?, null, 'Etc', 5, 1, 1, 0, 1, null)", [(f"Made-up item {n}",) for n in range(5_000)])
    store._every = None  # what it keeps of the visits: these were not written through it
    store.changes += 1
    game.analyzer.page.search("Opal")
    parts = game.page()
    assert len(json.dumps(parts, ensure_ascii=False).encode()) < 100_000
    (chart,) = [part for part in parts[4]["parts"] if part["type"] == "chart"]
    assert 0 < len(chart["series"][0]["points"]) <= prices.MOST_POINTS
    built = []
    for name in ("item", "values", "sold_from", "listed_from", "days"):
        monkeypatch.setattr(prices, name, lambda *a: built.append(1))
    for _ in range(5):
        assert game.page() == parts
    assert built == []


def test_what_is_not_known_is_kept_as_unknown():
    game = Game()
    game.visit([row("Opal", 800)])
    assert game.store._db.execute("select server, channel, map from visits").fetchall() == [(None, None, "Free Market <1>")]
    game2 = Game()
    game2.show(shop([row("Opal", 800)]), channel=7)
    assert game2.analyzer.visits.open.channel == 7


def test_a_row_that_cannot_be_read_is_left_out():
    visits = Visits()
    out = visits.see(shop([None, {"name": "Opal"}, row("Garnet", 900)]), {}, 0.0)
    assert list(out[0][0].rows) == [Row("Garnet", None, "Etc", 900, 1, 1, False)]


def test_a_visit_left_open_by_a_crash_does_not_make_its_sales_count_twice(tmp_path):
    path = tmp_path / "scans.sqlite3"
    game = Game(Store(path))
    game.visit([row("Opal", 800, 10)], wait=JOIN + 1)
    game.show(shop([row("Opal", 800, 6)]))  # 4 sold; then the plugin is killed, without on_end
    game.analyzer.store._db.close()
    again = Game(Store(path), now=game.now + 60)
    again.visit([row("Opal", 800, 6)])
    assert [s["items"] for s in again.store.sales("Opal")] == [4]


def test_a_visit_that_did_not_see_every_stack_counts_no_drop():
    from collections import Counter
    two = Counter({Row("Opal", None, "Etc", 800, 1, 4, False): 2})
    sales, _ = compare(two, Counter({Row("Opal", None, "Etc", 800, 1, 4, False): 1}))  # the other stack was not scrolled to
    assert sales == []
    sales, _ = compare(two, Counter({Row("Opal", None, "Etc", 800, 1, 4, False): 1, Row("Opal", None, "Etc", 800, 1, 1, False): 1}))
    assert [(s.name, s.items) for s in sales] == [("Opal", 3)]


@pytest.mark.parametrize("sold_count", [0, 10])
def test_a_stack_that_sold_out_still_counts_as_seen_beside_one_that_dropped(sold_count):
    from collections import Counter
    before = Counter({Row("Opal", None, "Etc", 800, 1, 10, False): 2})
    now = Counter({Row("Opal", None, "Etc", 800, 1, sold_count, True): 1, Row("Opal", None, "Etc", 800, 1, 5, False): 1})
    sales, _ = compare(before, now)
    assert [(s.name, s.items) for s in sales] == [("Opal", 15)]


def opal(count=1, sold=False, price=800):
    return Row("Opal", None, "Etc", price, 1, count, sold)


def garnet(count=1, sold=False):
    return Row("Garnet", None, "Etc", 900, 1, count, sold)


def test_a_row_seen_for_sale_before_and_sold_now_is_a_sale():
    from collections import Counter
    sales, _ = compare(Counter({opal(): 1}), Counter({opal(sold=True): 1}))
    assert [(s.name, s.each, s.items) for s in sales] == [("Opal", 800, 1)]


def test_a_sold_row_the_previous_visit_never_saw_is_no_sale():
    from collections import Counter
    sales, _ = compare(Counter({opal(): 1}), Counter({opal(): 1, garnet(0, sold=True): 1}))
    assert sales == []


def test_a_sold_row_beside_the_rows_still_for_sale_that_were_seen_before_is_no_sale():
    from collections import Counter  # the previous visit did not scroll to the sold Opal row
    sales, _ = compare(Counter({opal(): 1}), Counter({opal(): 1, opal(0, sold=True): 1}))
    assert sales == []


def test_a_sold_row_counts_only_when_as_many_rows_were_seen_as_before():
    from collections import Counter  # the other Opal row was not scrolled to, and may be the one that sold
    sales, _ = compare(Counter({opal(5): 1, opal(3): 1}), Counter({opal(0, sold=True): 1}))
    assert sales == []


@pytest.mark.parametrize("other_shop_between", [False, True])
def test_a_visit_split_in_two_is_one_visit_and_counts_no_sale_against_itself(other_shop_between):
    game = Game()
    game.visit([row("Opal", 800, 4)], wait=JOIN + 1)  # an earlier visit that saw the top of the list only
    game.show(shop([row("Opal", 800, 4)]))
    if other_shop_between:
        game.show(shop([row("Topaz", 700)], "Seller B"))
    game.show(None, GONE + 1)  # the window hidden, say by a lit button
    game.show(None)
    for _ in range(2):
        game.show(shop([row("Opal", 800, 1), row("Garnet", 900, 0, sold=True)], top=False))  # seen again, scrolled down
    game.show(None, GONE + 1)
    game.show(None)
    shops = game.store._db.execute("select seller, count(*) from visits group by seller order by seller").fetchall()
    assert shops == ([("Seller A", 2), ("Seller B", 1)] if other_shop_between else [("Seller A", 2)])
    assert game.store.sales("Opal") == [] and game.store.sales("Garnet") == []


def test_the_same_shop_seen_again_after_a_while_is_a_new_visit_with_its_sales():
    game = Game()
    game.visit([row("Opal", 800, 4), row("Garnet", 900, 1)], wait=JOIN + 1)
    game.visit([row("Opal", 800, 4), row("Garnet", 900, 0, sold=True)])
    assert game.store.counts()[0] == 2
    assert [(s["each"], s["items"]) for s in game.store.sales("Garnet")] == [(900, 1)] and game.store.sales("Opal") == []


def test_a_sold_row_counts_where_the_stock_shows_no_drop():
    from collections import Counter  # one of two Opal rows sold; a new, larger Opal row hides it from the stock's total
    sales, _ = compare(Counter({opal(1): 2}), Counter({opal(0, sold=True): 1, opal(5): 1}))
    assert [(s.name, s.each, s.items) for s in sales] == [("Opal", 800, 1)]


def test_a_shop_looked_into_every_minute_is_still_compared_now_and_then():
    game = Game()
    for look in range(12):  # ten minutes, a look every 50 seconds; three Opal sold after the sixth look
        game.visit([row("Opal", 800, 10 if look < 6 else 7)], wait=50)
    assert game.store.counts()[0] >= 2
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(800, 3)]
    assert LONGEST > JOIN


# The player's own shop: its seller is the character's name (`character_name_folded`), made up here like every other name


def _own(store):
    return store._db.execute("select seller, own from visits order by id").fetchall()


def test_the_player_s_own_shop_is_marked_and_another_s_is_not():
    game = Game()
    for _ in range(2):  # the player's own shop gathers a row once two pictures in a row show it
        game.show(shop([row("Opal", 800)], "Hero A"), player="Hero A")
    game.show(shop([row("Opal", 750)], "Seller B"), player="Hero A")
    game.show(None, GONE + 1)
    game.show(None)
    assert _own(game.store) == [("Hero A", 1), ("Seller B", 0)]
    assert {(l["seller"], l["own"]) for l in game.store.listings()} == {("Hero A", True), ("Seller B", False)}


def test_the_mark_is_unknown_while_the_character_s_name_is_not_known():
    game = Game()
    game.visit([row("Opal", 800)])
    assert _own(game.store) == [("Seller A", None)]
    assert game.store.listings()[0]["own"] is None


def test_a_name_read_later_in_the_visit_marks_it_when_it_is_written_again():
    game = Game()
    game.show(shop([row("Opal", 800)], "Hero A"))  # written at once, the name not read yet
    assert _own(game.store) == [("Hero A", None)]
    game.show(None, GONE + 1)
    game.show(None)  # ended, then reopened within JOIN seconds, with the name read now
    game.show(shop([row("Opal", 800)], "Hero A"), player="Hero A")
    assert _own(game.store) == [("Hero A", 1)]
    game.show(shop([row("Opal", 800)], "Hero A"))  # the name not seen for a moment: the visit keeps it
    game.show(None, GONE + 1)
    game.show(None)
    assert _own(game.store) == [("Hero A", 1)]


def test_prices_of_a_shop_seen_while_the_character_s_name_is_not_known_are_kept_and_count():
    """Neither the player's own nor another's: the overlay names its seller, and its rows are kept and count toward the market price
    like any shop's, as the player's own do (`test_the_player_s_own_listings_and_sales_still_count_in_prices`)."""
    from leafpeek.plugin import Row as PanelRow
    game = Game(now=NOW)
    for seller in ("Seller A", "Seller B"):  # a price needs three shops
        listed(game.store, seller, "Opal", 900, NOW - 100)
    assert prices.values(game.store, "Opal", game.now).listed is None
    for _ in range(2):
        drawn = game.show(shop([row("Opal", 800, 5)], "Hero A"))
    assert [r.parts for r in drawn if isinstance(r, PanelRow)][-1] == ("Hero A's shop: 0 good and 0 bad deals",)
    game.show(None, GONE + 1)
    game.show(None)
    assert [(r["name"], r["own"]) for r in game.store.listings() if r["seller"] == "Hero A"] == [("Opal", None)]
    assert prices.values(game.store, "Opal", game.now).listed == prices.MarketValue(900, "listed by 3 shops")
    assert prices.values(game.store, "Opal", game.now, leave_out="Hero A").listed is None  # nor is it judged against itself meanwhile


def test_the_overlay_calls_the_player_s_own_shop_theirs_in_another_colour():
    from leafpeek.plugin import Row as PanelRow
    from leafpeek.plugins.market_analyzer.main import GREEN, OWN
    game = Game()
    mine = [r for r in game.show(shop([row("Opal", 800)], "Hero A"), player="Hero A") if isinstance(r, PanelRow)][-1]
    other = [r for r in game.show(shop([row("Opal", 800)], "Seller B"), player="Hero A") if isinstance(r, PanelRow)][-1]
    unknown = [r for r in game.show(shop([row("Opal", 800)], "Seller C")) if isinstance(r, PanelRow)][-1]
    assert (mine.parts, mine.colour) == (("Your shop",), OWN)
    assert (other.parts, other.colour) == (("Seller B's shop: 0 good and 0 bad deals",), GREEN)
    assert unknown.colour == GREEN and OWN != GREEN


def test_a_name_with_a_capital_i_or_a_lowercase_l_is_marked_too():
    """The status bar cannot tell a capital I from a lowercase l, so it offers the name with every I written as l; the
    seller is compared the same way."""
    from leafpeek.plugin import Row as PanelRow
    from leafpeek.plugins.market_analyzer.main import OWN
    game = Game()
    drawn = game.show(shop([row("Opal", 800)], "IvoIl"), player="lvoll")
    game.show(shop([row("Opal", 800)], "Ivy"), player="lvoll")
    game.show(None, GONE + 1)
    game.show(None)
    assert _own(game.store) == [("IvoIl", 1), ("Ivy", 0)]
    mine = [r for r in drawn if isinstance(r, PanelRow)][-1]
    assert (mine.parts, mine.colour) == (("Your shop",), OWN)


def test_the_last_known_name_marks_the_shop_while_the_status_bar_is_hidden():
    """The name changes only with the character, and the core forgets it then, so the last one read is used, as the
    Debugger does."""
    from leafpeek.plugin import Row as PanelRow
    from leafpeek.plugins.market_analyzer.main import OWN
    game = Game()
    drawn = game.show(shop([row("Opal", 800)], "Hero A"), player="Hero A", bar_shown=False)
    game.show(None, GONE + 1)
    game.show(None)
    assert _own(game.store) == [("Hero A", 1)]
    mine = [r for r in drawn if isinstance(r, PanelRow)][-1]
    assert (mine.parts, mine.colour) == (("Your shop",), OWN)


def test_two_programs_upgrading_one_older_database_at_once_both_open_it(tmp_path, monkeypatch):
    """Between one program looking at the columns and adding the mark, another may add it: the first must still open."""
    from leafpeek.plugins.market_analyzer import store as stored
    path = tmp_path / "scans.sqlite3"
    Store(path).close()  # the other program has added the column already
    monkeypatch.setattr(stored, "_columns", lambda db, table: {"id", "seller"})  # what this one saw before that
    Store(path).close()
    monkeypatch.undo()
    assert [r[1] for r in sqlite3.connect(path).execute("pragma table_info(visits)")].count("own") == 1


def test_the_page_says_which_listings_are_the_player_s_own():
    game = Game(now=NOW)
    for seller in ("Seller A", "Seller B"):
        listed(game.store, seller, "Opal", 800, NOW - 100)
    for _ in range(3):  # the player's own shop gathers a row once two pictures in a row show it, written each 10 seconds
        game.show(shop([row("Opal", 900)], "Hero A"), 5.0, player="Hero A")
    *_, tables = game.searched("Opal")
    expected = {("Seller A", None), ("Seller B", None), ("Hero A", "your shop")}  # the first two written with no character's name known
    (newest,) = game.page()[5]["parts"]
    assert {(r["cells"][3]["text"], r["cells"][3].get("unit")) for r in newest["rows"]} == expected
    assert {(r["cells"][0]["text"], r["cells"][0].get("unit")) for r in tables[SELLERS]["rows"]} == expected


def test_the_player_s_own_listings_and_sales_still_count_in_prices():
    game = Game(now=NOW)
    for seller in ("Seller A", "Seller B"):
        listed(game.store, seller, "Opal", 800, NOW - 100)
    for stock in (4, 1):  # two visits to the player's own shop, a minute apart: 3 sold between them
        for _ in range(2):  # the player's own shop gathers a row once two pictures in a row show it
            game.show(shop([row("Opal", 1100, stock)], "Hero A"), player="Hero A")
        game.show(None, JOIN + 1)
        game.show(None)
    assert _own(game.store)[-2:] == [("Hero A", 1), ("Hero A", 1)]
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(1100, 3)]
    assert prices.values(game.store, "Opal", game.now).listed == prices.MarketValue(800, "listed by 3 shops")
    assert prices.values(game.store, "Opal", game.now, leave_out="Hero A").listed is None  # its own rows are not judged against themselves


def test_an_older_database_gets_the_mark_and_keeps_its_visits(tmp_path):
    path = tmp_path / "scans.sqlite3"
    old = sqlite3.connect(path)  # the tables as the first Market Analyzer made them
    old.executescript("""
    create table visits (id integer primary key, seller text not null, server text, channel integer, map text,
        title text, started real not null, seen real not null, finished integer not null);
    create table listings (visit integer not null references visits(id), name text not null, item_id integer,
        category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
        rows integer not null, was real);
    create table sales (visit integer not null references visits(id), name text not null, item_id integer,
        category text, each real not null, items integer not null, time real not null);
    insert into visits values (1, 'Seller A', null, null, 'Free Market <1>', 't', 5.0, 6.0, 1);
    insert into listings values (1, 'Opal', null, 'Etc', 800, 1, 5, 0, 1, null);
    """)
    old.commit()
    old.close()
    game = Game(Store(path))
    assert game.store.listings()[0]["own"] is None and game.store.counts() == (1, 1)
    game.show(shop([row("Opal", 800, 5)], "Hero A"), player="Hero A")
    game.analyzer.close()
    assert _own(Store(path)) == [("Seller A", None), ("Hero A", 1)]
    Store(path).close()  # opened again: the column is not added twice


# The player's own shop kept open: cut into parts, each compared with the one before, when a row at the top of its list
# changes where it is (work item 2026-12-08-market-analyzer-compare-the-player-s-own-shop-while-it-stays-open-so-its-sales-are-recorded)


def _row(name, price, count=1, sold=False):
    return Row(name, None, "Etc", price, 1, count, sold)


def test_a_picture_at_the_top_is_compared_place_by_place():
    before = [_row("Opal", 800, 5), _row("Garnet", 900, 1), None]
    assert change(None, before) == SAME
    assert change(before, [_row("Opal", 800, 5), None, _row("Ruby", 700)]) == SAME  # places read in both only
    assert change(before, [_row("Opal", 800, 4), _row("Garnet", 900, 1), None]) == IN_PLACE
    assert change(before, [_row("Opal", 800, 5), _row("Garnet", 900, 0, sold=True), None]) == IN_PLACE
    assert change(before, [_row("Opal", 800, 4), _row("Ruby", 900, 1), None]) == OTHERWISE
    assert change(before, [_row("Opal", 750, 5), _row("Garnet", 900, 1), None]) == OTHERWISE
    assert change(before, [_row("Opal", 800, 5), _row("Garnet", 900, 1)]) == OTHERWISE


def _open(game, rows, seconds, top=True, seller="Hero A", player="Hero A", step=5.0):
    """The shop seen for `seconds`, a picture every `step` seconds."""
    for _ in range(int(seconds / step)):
        game.show(shop(rows, seller, top=top), step, player=player)


def _sales(store, name):
    return [(s["each"], s["items"]) for s in store.sales(name)]


def _newest(store):
    newest = store._db.execute("select max(id) from visits").fetchone()[0]
    return sorted(store._db.execute("select name, count, sold from listings where visit = ?", (newest,)).fetchall())


def test_the_player_s_own_shop_left_open_records_its_sales_while_open():
    game = Game()
    _open(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], 300)
    assert _sales(game.store, "Opal") == []
    _open(game, [row("Opal", 800, 4), row("Garnet", 900, 1)], 300)
    assert _sales(game.store, "Opal") == [(800, 1)]  # recorded while the shop is still open
    _open(game, [row("Opal", 800, 3), row("Garnet", 900, 1)], 300)
    _open(game, [row("Opal", 800, 3), row("Garnet", 900, 0, sold=True)], 300)
    assert game.analyzer.visits.open is not None
    assert (_sales(game.store, "Opal"), _sales(game.store, "Garnet")) == ([(800, 1), (800, 1)], [(900, 1)])
    assert _newest(game.store) == [("Garnet", 0, 1), ("Opal", 3, 0)]
    game.show(None, GONE + 1)
    game.show(None)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Garnet")) == ([(800, 1), (800, 1)], [(900, 1)])
    assert game.store._db.execute("select count(*), sum(finished) from visits").fetchone() == (4, 4)


def test_a_change_seen_in_one_picture_only_is_no_sale():
    game = Game()
    _open(game, [row("Opal", 800, 5)], 60)
    _open(game, [row("Opal", 800, 4)], 5)
    _open(game, [row("Opal", 800, 5)], 60)
    assert _sales(game.store, "Opal") == []
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)


@pytest.mark.parametrize("top", [False, None])
def test_a_change_not_seen_at_the_top_of_the_list_cuts_nothing(top):
    game = Game()
    for count in (5, 4, 3):
        _open(game, [row("Opal", 800, count)], 60, top=top)
    assert _sales(game.store, "Opal") == []
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)


@pytest.mark.parametrize("player", ["Hero B", None])
def test_another_player_s_shop_is_not_cut(player):
    game = Game()
    for count in (5, 4, 3):
        _open(game, [row("Opal", 800, count)], 60, player=player)
    assert _sales(game.store, "Opal") == []
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)


def test_a_change_otherwise_keeps_the_listings_current_but_counts_no_sale():
    game = Game()
    _open(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], 60)
    _open(game, [row("Opal", 800, 4), row("Ruby", 700, 1)], 60)
    assert game.store._db.execute("select count(*) from visits").fetchone() == (2,)
    assert _newest(game.store) == [("Opal", 4, 0), ("Ruby", 1, 0)]
    assert _sales(game.store, "Opal") == []
    _open(game, [row("Opal", 800, 3), row("Ruby", 700, 1)], 60)
    assert game.store._db.execute("select count(*) from visits").fetchone() == (3,)
    assert _sales(game.store, "Opal") == [(800, 1)]


def test_a_covered_row_neither_hides_nor_makes_a_change():
    game = Game()
    _open(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], 60)
    _open(game, [None, row("Garnet", 900, 1)], 60)  # the pointer over the Opal row
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)
    game.show(shop([row("Opal", 800, 4), row("Garnet", 900, 1)], "Hero A", top=True), player="Hero A")
    game.show(shop([None, row("Garnet", 900, 1)], "Hero A", top=True), player="Hero A")  # covered again: no second sight
    assert _sales(game.store, "Opal") == []
    _open(game, [row("Opal", 800, 4), row("Garnet", 900, 1)], 10)
    assert _sales(game.store, "Opal") == [(800, 1)]


def test_two_changes_each_seen_once_with_the_other_place_covered_are_no_sale():
    """Review round 1, finding A: the Opal drop is seen only in the first picture (the Garnet row covered) and the
    Garnet sale only in the second (the Opal row covered). Neither change is seen twice, so nothing is cut or sold."""
    game = Game()
    _open(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], 60)
    game.show(shop([row("Opal", 800, 4), None], "Hero A", top=True), player="Hero A")
    game.show(shop([None, row("Garnet", 900, 0, sold=True)], "Hero A", top=True), player="Hero A")
    _open(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], 60)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Garnet")) == ([], [])
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)


def test_a_change_covered_in_the_second_picture_waits_for_a_second_clear_sight():
    """The second picture covers the Opal place, and the third misreads it once: the Opal count is taken only when two
    pictures in a row read it the same."""
    game = Game()
    _open(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], 60)
    game.show(shop([row("Opal", 800, 4), row("Garnet", 900, 1)], "Hero A", top=True), player="Hero A")
    game.show(shop([None, row("Garnet", 900, 0, sold=True)], "Hero A", top=True), player="Hero A")
    game.show(shop([row("Opal", 800, 3), row("Garnet", 900, 0, sold=True)], "Hero A", top=True), player="Hero A")
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)
    _open(game, [row("Opal", 800, 4), row("Garnet", 900, 0, sold=True)], 10)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Garnet")) == ([(800, 1)], [(900, 1)])


def test_a_change_is_taken_only_when_every_changed_place_is_read_the_same_in_both_pictures():
    top = [_row("Opal", 800, 5), _row("Garnet", 900, 1)]
    opal_down = [_row("Opal", 800, 4), _row("Garnet", 900, 1)]
    assert confirmed(top, opal_down, opal_down) == opal_down
    assert confirmed(top, opal_down, [_row("Opal", 800, 4), None]) == opal_down  # an unchanged place covered in one
    assert confirmed(top, [_row("Opal", 800, 4), None], [None, _row("Garnet", 900, 0, sold=True)]) is None
    assert confirmed(top, opal_down, [_row("Opal", 800, 4), _row("Garnet", 900, 0, sold=True)]) is None
    assert confirmed(top, opal_down, [None, _row("Garnet", 900, 1)]) is None
    assert confirmed(top, opal_down, [_row("Opal", 800, 3), _row("Garnet", 900, 1)]) is None
    shorter = [_row("Opal", 800, 4)]  # another number of places: no place is known, so only a place read in both is taken
    assert confirmed(top, shorter, shorter) == shorter and confirmed(top, shorter, [None]) == [None]
    assert confirmed(top, shorter, [_row("Opal", 800, 3)]) is None


def test_a_sale_made_while_the_window_was_hidden_is_seen_at_the_top():
    game = Game()
    _open(game, [row("Opal", 800, 5)], 30)
    game.show(None, GONE + 1)
    game.show(None)
    _open(game, [row("Opal", 800, 4)], 30)
    assert _sales(game.store, "Opal") == [(800, 1)]


def test_a_sale_is_dated_when_the_change_was_first_seen():
    game = Game()
    _open(game, [row("Opal", 800, 5)], 60)
    first = game.now
    _open(game, [row("Opal", 800, 4)], 60)
    assert [s["time"] for s in game.store.sales("Opal")] == [first]


def test_a_new_part_gathers_nothing_from_before_its_cut():
    game = Game()
    _open(game, [row("Opal", 800, 5), row("Ruby", 700, 1), *REST[2:]], 30)
    _open(game, [row("Garnet", 900, 2), row("Topaz", 600, 1)], 30, top=False)  # scrolled down
    _open(game, [row("Opal", 800, 4), row("Ruby", 700, 1), *REST[2:]], 30)
    assert _newest(game.store) == [("Opal", 4, 0), *RESTS[2:], ("Ruby", 1, 0)]
    assert _sales(game.store, "Opal") == [(800, 1)] and _sales(game.store, "Garnet") == []


def test_cutting_can_be_switched_on_for_every_shop():
    visits = Visits(parted=lambda visit: True)
    out = []
    for at, count in enumerate((5, 5, 4, 4)):
        out += visits.see(shop([row("Opal", 800, count)], top=True), {}, float(at))
    assert [ended for _, ended in out] == [False, True, False]  # the first part written, ended, and the next part written
    assert out[0][0] is out[1][0] and out[2][0] is visits.open and visits.open.started == 2.0
    assert out[1][0].rows == Counter({_row("Opal", 800, 5): 1}) and visits.open.rows == Counter({_row("Opal", 800, 4): 1})


# Review round 2, finding C: a value enters the top view, and a part's rows, only once two pictures in a row read it the
# same, whether its place was read before or not.


def _see(game, rows, top=True, times=1):
    for _ in range(times):
        game.show(shop(rows, "Hero A", top=top), player="Hero A")


def _visits(store):
    return store._db.execute("select count(*) from visits").fetchone()[0]


def test_a_place_covered_when_the_shop_opened_and_then_read_once_wrong_makes_no_sale():
    game = Game()
    _see(game, [row("Opal", 800, 5), None], times=10)  # the pointer over the Ruby row from the start
    _see(game, [row("Opal", 800, 5), row("Ruby", 700, 4)])  # its first reading, wrong
    _see(game, [row("Opal", 800, 5), row("Ruby", 700, 3)], times=40)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby"), _visits(game.store)) == ([], [], 1)
    assert _newest(game.store) == [("Opal", 5, 0), ("Ruby", 3, 0)]


def test_the_shop_s_first_picture_read_wrong_makes_no_sale():
    game = Game()
    _see(game, [row("Opal", 800, 6)])  # misread once as the shop opens
    _see(game, [row("Opal", 800, 5)], times=40)
    assert (_sales(game.store, "Opal"), _visits(game.store)) == ([], 1)
    assert _newest(game.store) == [("Opal", 5, 0)]


def test_a_place_covered_in_both_pictures_of_a_cut_keeps_its_count():
    game = Game()
    _see(game, [row("Opal", 800, 5), row("Ruby", 700, 3)], times=10)
    _see(game, [row("Opal", 800, 4), None], times=2)  # a sale, the Ruby row covered in both pictures
    _see(game, [row("Opal", 800, 4), row("Ruby", 700, 4)])  # then read once wrong
    _see(game, [row("Opal", 800, 4), row("Ruby", 700, 3)], times=40)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby"), _visits(game.store)) == ([(800, 1)], [], 2)
    assert _newest(game.store) == [("Opal", 4, 0), ("Ruby", 3, 0)]


def test_a_count_read_once_wrong_and_then_covered_until_the_shop_closes_is_no_sale():
    game = Game()
    _see(game, [row("Opal", 800, 5), row("Ruby", 700, 3)], times=10)
    _see(game, [row("Opal", 800, 4), None], times=2)
    _see(game, [row("Opal", 800, 4), row("Ruby", 700, 2)])  # read once wrong
    _see(game, [row("Opal", 800, 4), None], times=30)
    game.show(None, GONE + 1)
    game.show(None, JOIN + 10)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby")) == ([(800, 1)], [])
    assert _newest(game.store) == [("Opal", 4, 0), ("Ruby", 3, 0)]


def test_a_new_row_read_once_wrong_after_the_list_grows_is_no_sale():
    game = Game()
    _see(game, [row("Opal", 800, 5), row("Garnet", 900, 1)], times=10)
    _see(game, [row("Opal", 800, 5), row("Garnet", 900, 1), None], times=2)  # a row added, covered in both pictures
    _see(game, [row("Opal", 800, 5), row("Garnet", 900, 1), row("Ruby", 700, 4)])  # its first reading, wrong
    _see(game, [row("Opal", 800, 5), row("Garnet", 900, 1), None])  # and covered in the next picture
    _see(game, [row("Opal", 800, 5), row("Garnet", 900, 1), row("Ruby", 700, 3)], times=10)
    _see(game, [row("Opal", 800, 4), row("Garnet", 900, 1), row("Ruby", 700, 3)], times=10)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby")) == ([(800, 1)], [])
    assert _newest(game.store) == [("Garnet", 1, 0), ("Opal", 4, 0), ("Ruby", 3, 0)]


def test_a_place_first_read_once_wrong_after_the_shop_is_opened_again_is_no_sale():
    game = Game()
    _see(game, [row("Opal", 800, 5), None], times=10)
    game.show(None, GONE + 1)
    game.show(None)
    _see(game, [row("Opal", 800, 5), row("Ruby", 700, 4)])  # opened again within a minute, first reading wrong
    _see(game, [row("Opal", 800, 5), None])
    _see(game, [row("Opal", 800, 5), row("Ruby", 700, 3)], times=40)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby"), _visits(game.store)) == ([], [], 1)


def test_a_row_seen_once_while_scrolled_does_not_join_the_part():
    game = Game()
    _see(game, [row("Opal", 800, 5), *REST[1:]], times=10)
    _see(game, [row("Ruby", 700, 4)], top=False)  # one picture scrolled down, read wrong
    _see(game, [row("Opal", 800, 5), *REST[1:]], times=10)
    _see(game, [row("Opal", 800, 4), *REST[1:]], times=10)  # a sale cuts the part
    _see(game, [row("Ruby", 700, 3)], top=False, times=10)
    game.show(None, GONE + 1)
    game.show(None)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby")) == ([(800, 1)], [])
    assert _newest(game.store) == [("Opal", 4, 0), *RESTS[1:], ("Ruby", 3, 0)]


def test_a_view_takes_a_place_only_when_two_pictures_read_it_the_same():
    top = [_row("Opal", 800, 5), None]
    assert confirmed(top, [_row("Opal", 800, 5), _row("Ruby", 700, 4)], [_row("Opal", 800, 5), None]) == top
    assert confirmed(top, [_row("Opal", 800, 5), _row("Ruby", 700, 4)], [_row("Opal", 800, 5), _row("Ruby", 700, 3)]) is None
    ruby = [_row("Opal", 800, 5), _row("Ruby", 700, 3)]
    assert confirmed(top, ruby, ruby) == ruby
    assert confirmed(None, [_row("Opal", 800, 5), None], [_row("Opal", 800, 5), _row("Ruby", 700, 3)]) == top
    assert confirmed(None, [_row("Opal", 800, 6)], [_row("Opal", 800, 5)]) is None


def test_rows_seen_once_before_the_character_s_name_was_known_are_dropped_once_it_is():
    game = Game()
    for rows, top in (([row("Opal", 800, 5), *REST[1:]], True), ([row("Ruby", 700, 4)], False), ([row("Opal", 800, 5), *REST[1:]], True)):
        game.show(shop(rows, "Hero A", top=top))  # no name known yet: an ordinary visit, gathering every row
    _see(game, [row("Opal", 800, 5), *REST[1:]], times=10)
    _see(game, [row("Opal", 800, 4), *REST[1:]], times=10)
    _see(game, [row("Ruby", 700, 3)], top=False, times=10)
    game.show(None, GONE + 1)
    game.show(None)
    assert (_sales(game.store, "Opal"), _sales(game.store, "Ruby")) == ([(800, 1)], [])


# One picture is taken in once, however often the plugin draws it: the host sends its state every 0.1 seconds, more often than
# a new picture is taken, and the plugin draws again after each click, typed text and table page.


AGAIN = {"click": {"type": "click", "id": "a button that is gone"}, "input": {"type": "input", "id": "a field", "text": "o"},
         "page": {"type": "page", "id": "a table", "offset": 20}, "state": None}  # None: the same state message once more


class Messages:
    """The plugin as `main` wires it, given the host's messages as `Plugin.run` gives them, with an analyzer and clock of its own."""

    def __init__(self, monkeypatch, picture_times=True):
        self.game, self.out, self.picture_times = Game(), io.StringIO(), picture_times
        self.plugin = main.plugin
        monkeypatch.setattr(main, "analyzer", self.game.analyzer)
        for name, value in (("_out", self.out), ("_state", None),
                            ("_actions", {"click": {}, "input": {}, "page": {}})):
            monkeypatch.setattr(self.plugin, name, value)

    def send(self, message, seconds=0.1):
        self.plugin.receive(message)
        self.game.now += seconds

    def message(self, rows, top=True, **kept):
        """The state after a new picture of the player's own shop, or with `rows` None of no shop. `kept` replaces fields of the message."""
        values = {"character_name_folded": {"value": "Hero A", "read_at": self.game.now, "visible": True}}
        if rows is not None:
            values["player_shop"] = {"value": shop(rows, "Hero A", top=top), "read_at": self.game.now, "visible": True}
        areas = {} if rows is None else {"player_shop": {"x": 100, "y": 50, "width": 300, "height": 400, "reason": "", "scale": 1}}
        return {"type": "state", "time": self.game.now, "values": values, "areas": areas, "scale": 1, "text_size": 1.0,
                "picture_time": self.game.now if self.picture_times else None, **kept}

    def picture(self, rows, top=True, again=()):
        """A new picture, then the messages `again` names before the next one."""
        message = self.message(rows, top)
        self.send(message)
        for kind in again:
            self.send(AGAIN[kind] or message)

    def drawn(self):
        return [json.loads(line) for line in self.out.getvalue().splitlines()]


@pytest.mark.parametrize("picture_times", [True, False])  # False: an older LeafPeek, whose messages have no picture's time
@pytest.mark.parametrize("again", list(AGAIN))
def test_one_misread_picture_drawn_again_does_not_cut_the_visit(monkeypatch, again, picture_times):
    host = Messages(monkeypatch, picture_times)
    for _ in range(3):
        host.picture([row("Opal", 800, 5)])
    host.picture([row("Opal", 800, 4)], again=[again, again])  # misread once
    for _ in range(3):
        host.picture([row("Opal", 800, 5)])
    assert (_sales(host.game.store, "Opal"), _visits(host.game.store)) == ([], 1)
    assert host.game.analyzer.visits.open.rows == Counter({_row("Opal", 800, 5): 1})


@pytest.mark.parametrize("again", list(AGAIN))
def test_a_row_misread_in_one_picture_drawn_again_is_not_kept(monkeypatch, again):
    host = Messages(monkeypatch)
    for _ in range(2):
        host.picture([row("Opal", 800, 5)])
    host.picture([row("Ruby", 700, 4)], top=False, again=[again])  # scrolled down, and misread once
    for _ in range(2):
        host.picture([row("Ruby", 700, 3)], top=False)
    assert host.game.analyzer.visits.open.rows == Counter({_row("Opal", 800, 5): 1, _row("Ruby", 700, 3): 1})


def test_two_pictures_that_show_the_same_rows_still_confirm_each_other(monkeypatch):
    host = Messages(monkeypatch)
    for count in (5, 5, 4, 4):
        host.picture([row("Opal", 800, count)], again=["click", "state"])
    assert (_sales(host.game.store, "Opal"), _visits(host.game.store)) == ([(800, 1)], 2)


def sent_again(host, rows, times, top=True):
    """The share sends its last picture again, once a second, while the game stands still: it is read again, at its own new time."""
    first = host.game.now
    for _ in range(times):
        host.send(host.message(rows, top, new_picture_time=first), 1.0)


def test_a_picture_the_browser_share_sends_again_confirms_nothing(monkeypatch):
    """Criterion 9 of the item on player shops from a browser. Until then a misread picture sent again cut the visit and was kept."""
    host = Messages(monkeypatch)
    for _ in range(2):
        host.picture([row("Opal", 1449, 15)])
    sent_again(host, [row("Opal", 144, 15)], 4)  # misread once, and sent three times more
    host.picture([row("Opal", 1449, 15)])
    assert _visits(host.game.store) == 1 and host.game.analyzer.visits.open.rows == Counter({_row("Opal", 1449, 15): 1})


def test_a_row_misread_while_scrolled_and_sent_again_is_not_kept(monkeypatch):
    host = Messages(monkeypatch)
    for _ in range(2):
        host.picture([row("Opal", 800, 5)])
    sent_again(host, [row("Ruby", 700, 4)], 3, top=False)
    assert host.game.analyzer.visits.open.rows == Counter({_row("Opal", 800, 5): 1})


def test_a_visit_lasts_while_the_share_sends_its_picture_again(monkeypatch):
    """The shop is still in view then, so a seller covered in the next new picture is still known, and the visit ends when it closes."""
    host = Messages(monkeypatch)
    host.picture([row("Opal", 800, 5)])
    sent_again(host, [row("Opal", 800, 5)], 10)
    last, visit = host.game.now, host.game.analyzer.visits.open
    assert last - visit.seen <= 1.1
    host.send(host.message(None), GONE - 0.5)
    assert host.game.analyzer.visits.open is visit


def test_a_new_picture_whose_time_comes_a_message_later_is_taken_once(monkeypatch):
    """The host reads the times before the values: the values of a new picture can come with the times of the one before."""
    host = Messages(monkeypatch)
    for _ in range(2):
        host.picture([row("Opal", 800, 5)])
    before = host.game.now - 0.1
    ahead = host.message([row("Opal", 800, 4)])
    host.send({**ahead, "picture_time": before, "new_picture_time": before})
    host.send({**ahead, "new_picture_time": ahead["picture_time"]})
    for _ in range(2):
        host.picture([row("Opal", 800, 5)])
    assert (_sales(host.game.store, "Opal"), _visits(host.game.store)) == ([], 1)


def test_a_shop_s_first_picture_whose_time_comes_a_message_later_is_one_picture(monkeypatch):
    """Nothing was taken before it, so the first message is taken; the second, with the picture's own time, must not confirm it."""
    host = Messages(monkeypatch)
    host.picture(None)
    before = host.game.now - 0.1
    ahead = host.message([row("Opal", 144, 15)])  # misread
    host.send({**ahead, "picture_time": before, "new_picture_time": before})
    host.send({**ahead, "new_picture_time": ahead["picture_time"]})
    for _ in range(2):
        host.picture([row("Opal", 1449, 15)])
    host.send(host.message(None), GONE + 0.1)
    host.send(host.message(None))
    assert _visits(host.game.store) == 1  # the misreading, confirmed, would have been a visit of its own


def test_values_sent_ahead_of_their_picture_s_time_are_one_picture(monkeypatch):
    """The host reads the newest picture's time before the values, so a message can hold a new picture's values with the time of
    the one before; the next message holds the same values with their own time."""
    host = Messages(monkeypatch)
    for _ in range(2):
        host.picture([row("Opal", 800, 5)])
    misread = host.message([row("Opal", 800, 4)])
    host.send({**misread, "picture_time": misread["picture_time"] - 0.25})
    host.send(misread)
    for _ in range(2):
        host.picture([row("Opal", 800, 5)])
    assert (_sales(host.game.store, "Opal"), _visits(host.game.store)) == ([], 1)


@pytest.mark.parametrize("gone", ["not visible, no new picture", "not visible, no pictures at all", "seller covered, no new picture"])
def test_a_shop_gone_ends_its_visit_also_when_no_new_picture_arrives(monkeypatch, gone):
    host = Messages(monkeypatch)
    host.picture([row("Opal", 800, 5)])
    last = host.message([row("Opal", 800, 5)])
    host.send(last)
    shown = last["values"]["player_shop"]
    after = {**shown, "visible": False} if gone.startswith("not visible") else {**shown, "value": {**shown["value"], "seller": None}}
    message = {**last, "values": {**last["values"], "player_shop": after}}
    if gone == "not visible, no pictures at all":
        message["picture_time"] = None
    host.send(message, GONE - 0.2)
    assert host.game.analyzer.visits.open is not None
    host.send(message, 0.2)
    host.send(message)
    assert host.game.analyzer.visits.open is None


def test_the_panel_changes_at_once_after_a_click(monkeypatch):
    host = Messages(monkeypatch)
    host.picture([row("Opal", 800, 5)])
    host.send({"type": "click", "id": "kind all"})
    host.send({"type": "input", "id": "search", "text": "Opal"})
    before, clicked, after = host.drawn()
    assert before["web_panel"][0]["value"] == "" and after["web_panel"][0]["value"] == "Opal"
    assert after["panel"] == clicked["panel"] == before["panel"] and after["panel"] and after["data"] is None


def damaged(path, how):
    """A scans.sqlite3 that cannot be read, in one of three ways."""
    if how == "not a database":
        path.write_text("These are not the bytes of a database, only words written where one was expected to be. " * 2, encoding="utf-8")
    elif how == "page overwritten":
        store = Store(path)
        with store._db:
            store._db.executemany("insert into visits (seller, started, seen, finished) values (?, 0, 0, 1)", [("S" * 50,)] * 5000)
        store.close()
        data = bytearray(path.read_bytes())
        data[4096 * 3:4096 * 6] = b"A" * (4096 * 3)
        path.write_bytes(bytes(data))
    else:  # columns missing: a table made by hand
        db = sqlite3.connect(path)
        db.execute("create table visits (id integer primary key)")
        db.commit()
        db.close()


@pytest.mark.parametrize("how", ["not a database", "page overwritten", "columns missing"])
def test_a_damaged_database_is_set_aside_and_a_new_one_begun(tmp_path, how):
    path = tmp_path / "scans.sqlite3"
    damaged(path, how)
    before = path.read_bytes()
    store, notice = Store.opened(path)
    assert store.counts() == (0, 0)
    assert "scans-damaged.sqlite3" in notice
    assert (tmp_path / "scans-damaged.sqlite3").read_bytes() == before
    Game(store).visit([row("Opal", 800, 5)])
    assert store.counts() == (1, 1)
    store.close()
    assert Store(path).counts() == (1, 1)  # the new one is on the file


def test_a_database_that_cannot_be_opened_is_left_alone(tmp_path):
    path = tmp_path / "scans.sqlite3"
    path.mkdir()
    (path / "inside").write_text("kept", encoding="utf-8")
    store, notice = Store.opened(path)
    assert "could not be opened" in notice and store.counts() == (0, 0)
    assert path.is_dir() and (path / "inside").read_text(encoding="utf-8") == "kept"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["scans.sqlite3"]


def test_a_damaged_database_whose_journal_cannot_be_moved_is_left_alone(tmp_path, monkeypatch):
    """A new database is never begun beside the old one's journal, which SQLite would take for its own and play back into
    it. SQLite itself removes a journal that is not a real one when it opens the file, so the journal is put there just
    before the move, as a real one would still be there."""
    import os

    from leafpeek import plugin as library
    from leafpeek.plugins.market_analyzer import store as stored
    path = tmp_path / "scans.sqlite3"
    damaged(path, "not a database")
    before = path.read_bytes()
    real_link, real_set_aside = os.link, stored.set_aside

    def link(source, target):
        if str(source).endswith("-journal"):
            raise PermissionError("not allowed")
        real_link(source, target)

    def set_aside(path, companions=()):
        (tmp_path / "scans.sqlite3-journal").write_text("journal", encoding="utf-8")
        return real_set_aside(path, companions)

    monkeypatch.setattr(library.os, "link", link)
    monkeypatch.setattr(stored, "set_aside", set_aside)
    store, notice = Store.opened(path)
    assert "could not be moved aside" in notice and store.counts() == (0, 0)
    assert path.read_bytes() == before and (tmp_path / "scans.sqlite3-journal").read_text(encoding="utf-8") == "journal"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["scans.sqlite3", "scans.sqlite3-journal"]


def test_a_damaged_database_that_cannot_be_moved_aside_is_said_to_be_damaged(tmp_path, monkeypatch):
    """As on a disk that cannot give a file two names (FAT, say), where macOS refuses os.link."""
    import errno

    from leafpeek import plugin as library
    path = tmp_path / "scans.sqlite3"
    damaged(path, "not a database")
    before = path.read_bytes()

    def link(source, target):
        raise OSError(errno.ENOTSUP, "Operation not supported")

    monkeypatch.setattr(library.os, "link", link)
    store, notice = Store.opened(path)
    assert "is damaged and could not be moved aside" in notice and "Operation not supported" in notice
    assert store.counts() == (0, 0)
    assert path.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["scans.sqlite3"]
    store.close()


def test_a_damaged_database_is_kept_without_os_link(tmp_path, monkeypatch):
    """As in a browser, whose Python has no `os.link`."""
    monkeypatch.delattr("os.link")
    path = tmp_path / "scans.sqlite3"
    damaged(path, "not a database")
    before = path.read_bytes()
    store, notice = Store.opened(path)
    assert "scans-damaged.sqlite3" in notice and store.counts() == (0, 0)
    assert (tmp_path / "scans-damaged.sqlite3").read_bytes() == before
    store.close()


def test_a_good_database_is_opened_as_it_is(tmp_path):
    path = tmp_path / "scans.sqlite3"
    game = Game(Store(path))
    game.visit([row("Opal", 800, 5)])
    game.analyzer.close()
    store, notice = Store.opened(path)
    assert (store.counts(), notice) == ((1, 1), "")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["scans.sqlite3"]


@pytest.mark.parametrize("how", ["adding a column", "read-only file"])
def test_a_store_that_fails_after_opening_closes_its_file(tmp_path, monkeypatch, how):
    import contextlib

    from leafpeek.plugins.market_analyzer import store as stored
    from system_help import unwritable
    path = tmp_path / "scans.sqlite3"
    if how == "adding a column":  # an older database, without visits.own
        db = sqlite3.connect(path)
        db.executescript(stored.SCHEMA.replace(", own integer", ""))
        db.commit()
        db.close()

        def columns(db, table):
            raise sqlite3.OperationalError("database is locked")

        monkeypatch.setattr(stored, "_columns", columns)
    else:
        store = Store(path)
        with store._db:
            store._db.execute("insert into visits (seller, started, seen, finished) values ('Seller A', 0, 0, 0)")
        store.close()
    real, made = sqlite3.connect, []

    def connect(*args, **kwargs):
        made.append(real(*args, **kwargs))
        return made[-1]

    monkeypatch.setattr(stored.sqlite3, "connect", connect)
    with unwritable(path) if how == "read-only file" else contextlib.nullcontext():  # skipped for root, who may write anyway
        with pytest.raises(sqlite3.OperationalError):
            Store(path)
    with pytest.raises(sqlite3.ProgrammingError):
        made[0].execute("select 1")


def test_the_panel_says_when_the_database_was_set_aside():
    from leafpeek.plugin import Row as PanelRow
    from leafpeek.plugins.market_analyzer.main import RED
    game = Game()
    game.analyzer.open(Store(":memory:"), "scans.sqlite3 could not be read")
    drawn = [r for r in game.show(None) if isinstance(r, PanelRow)]
    assert (drawn[1].parts, drawn[1].colour) == (("scans.sqlite3 could not be read",), RED)


# Reading the database without changing it, for `leafpeek price` (the scrolled-item price item: spec decision 7, criterion 9)


def folder_state(folder):
    """Every file in the folder, by name, with its bytes and modification time."""
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(folder.iterdir())}


def _filled(path):
    store = Store(path)
    listed(store, "Seller A", "Opal", 800, NOW - 100)
    listed(store, "Seller B", "Opal", 900, NOW - 100)
    sold(store, "Seller A", "Opal", 850, NOW - 50)
    store.close()


def test_a_read_only_store_reads_what_a_running_one_holds_and_changes_nothing(tmp_path):
    import threading

    path = tmp_path / "scans.sqlite3"
    _filled(path)
    running = Store(path)
    from leafpeek.plugins.market_analyzer.visits import Visit
    visit = Visit("Seller C", "t", None, None, None, NOW - 10, NOW - 10, Counter({Row("Opal", None, "Etc", 700, 1, 1, False): 1}))
    threading.Thread(target=running.write, args=(visit, False, [], {})).start()  # a visit left open, written from another thread
    while running.changes == 0:
        pass
    before = folder_state(tmp_path)
    reader = Store.read_only(path)
    assert reader.listings("Opal") == running.listings("Opal") and reader.sales("Opal") == running.sales("Opal")
    with pytest.raises(sqlite3.Error):
        reader.write(visit, True, [], {})
    reader.close()
    assert folder_state(tmp_path) == before
    assert running._db.execute("select finished from visits where seller = 'Seller C'").fetchone() == (0,)  # still open
    running.close()


def test_a_read_only_store_reads_an_older_database_without_the_own_column(tmp_path):
    path = tmp_path / "scans.sqlite3"
    db = sqlite3.connect(path)
    db.executescript(STORE_SCHEMA.replace(", own integer", ""))
    db.execute("insert into visits (seller, started, seen, finished) values ('Seller A', ?, ?, 1)", (NOW, NOW))
    db.execute("insert into listings values (1, 'Opal', null, 'Etc', 800, 1, 1, 0, 1, null)")
    db.commit()
    db.close()
    before = folder_state(tmp_path)
    reader = Store.read_only(path)
    found = reader.listings("Opal")
    reader.close()
    assert [(r["name"], r["each"], r["own"]) for r in found] == [("Opal", 800, None)]
    assert folder_state(tmp_path) == before


def test_a_read_only_store_refuses_a_database_in_wal_mode_before_connecting(tmp_path):
    from leafpeek.plugins.market_analyzer.store import NotRollbackMode

    path = tmp_path / "scans.sqlite3"
    _filled(path)
    db = sqlite3.connect(path)
    assert db.execute("pragma journal_mode = wal").fetchone() == ("wal",)
    db.close()
    for companion in ("-wal", "-shm"):
        (tmp_path / f"scans.sqlite3{companion}").unlink(missing_ok=True)
    before = folder_state(tmp_path)
    with pytest.raises(NotRollbackMode):
        Store.read_only(path)
    assert folder_state(tmp_path) == before and list(before) == ["scans.sqlite3"]


def test_a_read_only_store_says_when_there_is_no_database_or_a_damaged_one(tmp_path):
    from leafpeek.plugins.market_analyzer.store import Damaged

    with pytest.raises(FileNotFoundError):
        Store.read_only(tmp_path / "missing.sqlite3")
    assert not (tmp_path / "missing.sqlite3").exists()
    (tmp_path / "empty.sqlite3").write_bytes(b"")
    with pytest.raises(FileNotFoundError):
        Store.read_only(tmp_path / "empty.sqlite3")
    (tmp_path / "short.sqlite3").write_bytes(b"x" * 50)
    with pytest.raises(Damaged):
        Store.read_only(tmp_path / "short.sqlite3")
    (tmp_path / "other.sqlite3").write_bytes(b"not a database " * 20)
    with pytest.raises(Damaged):
        Store.read_only(tmp_path / "other.sqlite3")
    other = tmp_path / "tables.sqlite3"
    db = sqlite3.connect(other)
    db.execute("create table visits (id integer primary key)")
    db.commit()
    db.close()
    with pytest.raises(Damaged):
        Store.read_only(other)


def hot_journal(tmp_path):
    """A database with a journal left by an interrupted write, made in this process: a connection with a tiny page cache
    changes far more pages than it holds, so pages spill into the database file and their old forms are in the journal;
    the two files are copied while the transaction is open, and no program is killed."""
    path = tmp_path / "live" / "scans.sqlite3"
    path.parent.mkdir()
    _filled(path)
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("pragma cache_size = 10")
    db.execute("begin")
    db.executemany("insert into listings values (1, ?, null, 'Etc', 1, 1, 1, 0, 1, null)", [("x" * 500,) for _ in range(20_000)])
    copy = tmp_path / "copy"
    copy.mkdir()
    for name in ("scans.sqlite3", "scans.sqlite3-journal"):
        (copy / name).write_bytes((path.parent / name).read_bytes())
    db.execute("rollback")
    db.close()
    return copy / "scans.sqlite3"


def test_a_read_only_store_says_a_database_needs_recovery_and_changes_nothing(tmp_path):
    from leafpeek.plugins.market_analyzer.store import NeedsRecovery

    path = hot_journal(tmp_path)
    before = folder_state(path.parent)
    with pytest.raises(NeedsRecovery):
        Store.read_only(path)
    assert folder_state(path.parent) == before


def test_the_data_folder_can_be_found_without_being_made(tmp_path, monkeypatch):
    from leafpeek.frames import data

    missing = tmp_path / "missing"
    monkeypatch.setenv("LEAFPEEK_DATA", str(missing))
    assert data.data_folder(make=False) == missing and not missing.exists()
    settings = tmp_path / "home" / "settings"
    settings.mkdir(parents=True)
    (settings / "core.yaml").write_text(f"data_folder: {tmp_path / 'elsewhere'}\n", encoding="utf-8")
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "home"))
    assert data.data_folder(make=False) == tmp_path / "elsewhere" and not (tmp_path / "elsewhere").exists()


# The player's own shop with a list too short to scroll (work item 2026-12-19-player-shops-read-the-scroll-bar-when-its-thumb-is-in-sight-...):
# its whole list is in sight, so a place past its last row is known to be empty.


def _short(game, *rows, times=2):
    """Pictures of the own shop that show its whole list."""
    for _ in range(times):
        game.show(shop(list(rows), "Hero A", top=True, bottom=True), player="Hero A")


def _close(game):
    game.show(None, GONE + 1)
    game.show(None)


def _sold(game):
    """Every sale in the store: its item and how many."""
    return sorted(game.store._db.execute("select name, items from sales").fetchall())


OPAL, GARNET, RUBY = row("Opal", 800, 5), row("Garnet", 900, 2), row("Ruby", 700, 4)


def test_a_sale_in_a_short_own_shop_is_recorded_while_it_is_open():
    game = Game()
    _short(game, OPAL, GARNET, times=20)
    _short(game, row("Opal", 800, 4), GARNET)
    assert game.analyzer.visits.open is not None and _sold(game) == [("Opal", 1)]
    _close(game)
    assert _sold(game) == [("Opal", 1)]


@pytest.mark.parametrize("covered", [1, 2, 4])
def test_a_cover_over_the_empty_places_of_a_short_list_ends_nothing(covered):
    """The reader gives a covered empty place as a row that is not read, so the list looks longer."""
    game = Game()
    _short(game, OPAL, GARNET)
    _short(game, OPAL, GARNET, *[None] * covered, times=4)
    _short(game, OPAL, None, None)
    _short(game, OPAL, GARNET)
    assert _visits(game.store) == 1 and _sold(game) == []
    _short(game, row("Opal", 800, 3), GARNET, *[None] * covered)  # a sale under the same cover is seen
    assert _sold(game) == [("Opal", 2)]


def test_items_put_into_a_short_shop_one_after_another_make_one_visit():
    game, items = Game(), [row(name, 100 * n, n) for n, name in enumerate(("Opal", "Garnet", "Ruby", "Topaz", "Amethyst", "Diamond"), 1)]
    for n in range(7):
        _short(game, *items[:n])
        _short(game, *[None] * min(6, n + 2))  # the window to put in the next one lies over the list
    _close(game)
    assert _visits(game.store) == 1 and _sold(game) == []
    assert [name for name, _, _ in _newest(game.store)] == sorted(i["name"] for i in items)


def test_a_second_stack_put_in_at_the_end_and_then_one_item_sold():
    for at in (0, 1):  # from the first stack, or from the second
        game = Game()
        _short(game, OPAL)
        _short(game, OPAL, OPAL)
        assert _visits(game.store) == 1 and _sold(game) == []
        _short(game, *[row("Opal", 800, 4) if n == at else OPAL for n in range(2)])
        _close(game)
        assert _sold(game) == [("Opal", 1)]


def test_a_row_put_in_while_another_row_sells():
    game = Game()
    _short(game, OPAL)
    _short(game, row("Opal", 800, 3), GARNET)
    assert _sold(game) == [("Opal", 2)]
    _short(game, row("Opal", 800, 3), row("Garnet", 900, 1))  # the new row's own sales count from then on
    assert _sold(game) == [("Garnet", 1), ("Opal", 2)]


def test_a_second_stack_put_in_while_the_first_sells_never_counts_too_much():
    """5 became 4 and 3 more were put up after it. A new row goes to the list's end, so the first place says that one was sold."""
    game = Game()
    _short(game, OPAL)
    _short(game, row("Opal", 800, 4), row("Opal", 800, 3))
    _close(game)
    assert _sold(game) == [("Opal", 1)]


@pytest.mark.parametrize("taken", [0, 1, 2])
def test_a_row_taken_out_is_no_sale(taken):
    """The rows below move up, also where they show the same item at the same price as the row taken out."""
    for rows in ([OPAL, GARNET, RUBY], [OPAL, row("Opal", 800, 3), row("Opal", 800, 1)]):
        game = Game()
        _short(game, *rows)
        _short(game, *rows[:taken], *rows[taken + 1:])
        _short(game, *rows[:taken], *rows[taken + 1:])
        _close(game)
        assert _sold(game) == []


@pytest.mark.parametrize("whole", [True, False], ids=["short", "six places"])
def test_a_row_taken_out_while_the_places_below_are_covered_is_no_sale(whole):
    """Opal 5, 3 and 1: with the first taken out and the rest covered, the first place goes from 5 to 3, as when 2 are sold."""
    game, rest = Game(), [row("Topaz", 600, 1), row("Amethyst", 500, 1), row("Diamond", 400, 1)] if not whole else []
    rows = [OPAL, row("Opal", 800, 3), row("Opal", 800, 1), *rest]
    show = lambda *rows: _short(game, *rows) if whole else _see(game, list(rows), times=2)
    show(*rows)
    show(rows[1], *[None] * (len(rows) - 1))
    show(*rows[1:], *([] if whole else [row("Emerald", 300, 1)]))
    _close(game)
    assert _sold(game) == []


@pytest.mark.parametrize("below", [False, True])
def test_a_sale_in_the_last_place_of_six_counts_once_the_page_below_is_known(below):
    """Until then the row can have been taken out, and one like it have moved up from below: also when only the last page was seen, since nobody knows that no other lies between."""
    game, rows = Game(), [row("Opal", 100 * n, 5) for n in range(1, 7)]
    if below:
        for _ in range(2):
            game.show(shop([row("Garnet", 900)], "Hero A", top=False, bottom=True), player="Hero A")
    _see(game, rows, times=2)
    _see(game, rows[:5] + [row("Opal", 600, 4)], times=2)
    assert _sold(game) == []
    if below:
        for _ in range(2):
            game.show(shop([row("Garnet", 900)], "Hero A", top=False, bottom=True), player="Hero A")
        _close(game)
        assert _sold(game) == [("Opal", 1)]


def test_a_short_list_that_grows_to_seven_rows_and_shrinks_back_makes_up_no_sale():
    game = Game()
    six = [row(name, 100 * n, 5) for n, name in enumerate(("Opal", "Garnet", "Ruby", "Topaz", "Amethyst", "Opal"), 1)]
    seventh = row("Opal", 100, 2)  # the same item at the same price as the first row
    _short(game, *six)
    for _ in range(2):
        game.show(shop([seventh], "Hero A", top=False, bottom=True), player="Hero A")  # the game shows the new row, on a page of its own
    _see(game, six, times=2)  # scrolled up: the list goes on
    assert _visits(game.store) == 1 and _sold(game) == []
    _see(game, [row("Opal", 100, 4), *six[1:]], times=2)  # one sold while there are seven
    for _ in range(2):
        game.show(shop([seventh], "Hero A", top=False, bottom=True), player="Hero A")
    _short(game, row("Opal", 100, 4), *six[1:])  # the seventh taken out
    _short(game, row("Opal", 100, 4), *six[2:], seventh)  # or put back, and the second taken out
    _short(game, row("Opal", 100, 4), *six[2:])
    _close(game)
    found = _sold(game)
    assert sum(items for _, items in found) <= 1 and {name for name, _ in found} <= {"Opal"}


def test_a_place_past_the_rows_is_known_to_be_empty_only_when_the_whole_list_is_in_sight():
    """With the last row not known to show, or not showing, fewer places are another list, as before."""
    for bottom in (None, False):
        game = Game()
        for rows in ([OPAL], [OPAL], [OPAL, GARNET], [OPAL, GARNET]):
            game.show({**shop(rows, "Hero A", top=True, bottom=False), "last_row_visible": bottom}, player="Hero A")
        assert _visits(game.store) == 2


def test_the_last_row_taken_out_is_listed_no_more():
    game = Game()
    _short(game, OPAL, GARNET)
    _short(game, OPAL)
    assert _sold(game) == [] and _newest(game.store) == [("Opal", 5, 0)]


def test_a_sale_above_a_place_that_was_never_read_is_not_certain():
    """The row can have been taken out, and the one below, which nobody read, have moved up."""
    game = Game()
    _short(game, OPAL, None)
    _short(game, row("Opal", 800, 4), None)
    assert _sold(game) == []
