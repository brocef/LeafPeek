"""The Market Analyzer, with made-up shops: every seller and title here is invented, never a real player's."""

import json
import sqlite3

import pytest

from leafpeek.plugin import Area, Box, State, Text, Value
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.main import Analyzer
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, LONGEST, Row, Visits, compare

DAY = prices.DAY


def row(name, price, count=1, per_bundle=1, sold=False, category="Etc", place=(0, 0, 200, 36)):
    return {"name": name, "id": None, "category": category, "count": count, "per_bundle": per_bundle, "price": price, "sold": sold, "place": list(place)}


def shop(rows, seller="Seller A", title="Made-up wares"):
    return {"title": title, "seller": seller, "rows": rows}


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

    def show(self, value, seconds=0.5, **context):
        drawn = list(self.analyzer.rows(self.state(value, **context)))
        self.now += seconds
        return drawn

    def visit(self, *pictures, seller="Seller A", wait=GONE + 1):
        for rows in pictures:
            self.show(shop(rows, seller))
        self.show(None, wait)
        self.show(None)

    @property
    def store(self):
        return self.analyzer.store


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


def listed(store, seller, name, each, when, count=1):
    from leafpeek.plugins.market_analyzer.visits import Visit
    from collections import Counter
    visit = Visit(seller, "t", None, None, None, when, when, Counter({Row(name, None, "Etc", each, 1, count, False): 1}))
    store.write(visit, True, [], {})


def sold(store, seller, name, each, when):
    from leafpeek.plugins.market_analyzer.visits import Sale, Visit
    from collections import Counter
    visit = Visit(seller, "t", None, None, None, when, when, Counter())
    store.write(visit, True, [Sale(name, None, "Etc", each, 1)], {})


NOW = 10_000_000.0


def test_the_usual_price_comes_from_listings_of_three_shops_and_leaves_out_jokes():
    store = Store(":memory:")
    listed(store, "Seller A", "Opal", 800, NOW - 100)
    listed(store, "Seller B", "Opal", 900, NOW - 100)
    assert prices.usual(store, "Opal", NOW) is None  # two shops are too few
    listed(store, "Seller C", "Opal", 850, NOW - 100)
    listed(store, "Seller D", "Opal", 85_000, NOW - 100)  # a joke price
    assert prices.usual(store, "Opal", NOW) == prices.Usual(850, "listed by 4 shops")
    assert prices.usual(store, "Opal", NOW, leave_out="Seller C").price == 850  # 800, 900 and the joke left out
    listed(store, "Seller A", "Opal", 700, NOW - 50)  # its newer listing counts, not the older
    assert prices.usual(store, "Opal", NOW, leave_out="Seller B").price == 775  # 700 and 850; the older 800 would give 825
    assert prices.usual(store, "Opal", NOW + 8 * DAY) is None  # older than a week


def test_the_usual_price_comes_from_sales_when_there_are_ten_choosing_the_shortest_window():
    store = Store(":memory:")
    for n in range(3):
        listed(store, f"Seller {n}", "Opal", 2000, NOW - 100)
    for n in range(10):
        sold(store, "Seller X", "Opal", 700 + n, NOW - 2 * DAY)
    assert prices.usual(store, "Opal", NOW) == prices.Usual(704.5, "sold, last 3 days")
    for n in range(10):
        sold(store, "Seller Y", "Opal", 600, NOW - 100)
    assert prices.usual(store, "Opal", NOW) == prices.Usual(600, "sold, last 1 day")
    sold(store, "Seller Z", "Opal", 60_000_000, NOW - 50)  # a joke
    assert prices.usual(store, "Opal", NOW).price == 600


def test_a_row_cheaper_than_usual_is_marked_on_the_game_and_others_are_not():
    game = Game(now=NOW)
    for seller, each in (("Seller A", 1000), ("Seller B", 1000), ("Seller C", 1000)):
        listed(game.store, seller, "Opal", each, NOW - 100)
        listed(game.store, seller, "Zard", each, NOW - 100)
    rows = [row("Opal", 770, place=(10, 20, 200, 36)), row("Opal", 1200, place=(10, 60, 200, 36)), row("Garnet", 1, place=(10, 100, 200, 36)),
            row("Zard", 10, category="Equip", place=(10, 140, 200, 36))]
    drawn = game.show(shop(rows, "Seller D"))
    assert [d for d in drawn if isinstance(d, Box)] == [Box(110, 70, 200, 36, "#40ff80")]
    assert [d.text for d in drawn if isinstance(d, Text)] == ["-23%"]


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
    analyzer = game.analyzer
    assert analyzer.data()["search"] is None
    analyzer.clicked("search opal")
    found = analyzer.data()["search"]["item"]
    assert found["name"] == "Opal" and found["summary"]["usual"] == 800 and found["summary"]["listings"] == 3
    assert [l["seller"] for l in found["listings"]] == ["Seller A", "Seller B", "Seller C"] and found["listings"][0]["vs_usual"] == 0
    assert len(found["history"]["listed"]) == 3
    analyzer.clicked("search o")
    assert analyzer.data()["search"]["matches"] == ["Blue Potion", "Opal"]
    analyzer.clicked("search Nothing Like It")
    assert analyzer.data()["search"] == {"asked": "Nothing Like It", "item": None, "matches": []}


def test_the_data_stays_small_and_is_built_only_when_something_changed(monkeypatch):
    game = Game(now=NOW)
    store = game.store
    with store._db:
        store._db.executemany("insert into visits values (?, ?, null, null, null, 't', ?, ?, 1, null)", [(n, f"Seller {n}", NOW - n, NOW - n) for n in range(1, 20_001)])
        store._db.executemany("insert into listings values (?, 'Opal', null, 'Etc', ?, 1, 1, 0, 1, null)", [(n, 700 + n % 300) for n in range(1, 20_001)])
        store._db.executemany("insert into listings values (1, ?, null, 'Etc', 5, 1, 1, 0, 1, null)", [(f"Made-up item {n}",) for n in range(5_000)])
    store.changes += 1
    game.analyzer.clicked("search Opal")
    data = game.analyzer.data()
    assert len(json.dumps(data, ensure_ascii=False).encode()) < 100_000
    assert len(data["search"]["item"]["history"]["listed"]) <= prices.MOST_POINTS
    built = []
    monkeypatch.setattr(prices, "search", lambda *a: built.append(1))
    for _ in range(5):
        game.analyzer.data()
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
    game.visit([row("Opal", 800, 1), row("Garnet", 900, 0, sold=True)])  # seen again, scrolled down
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


def test_the_overlay_calls_the_player_s_own_shop_theirs_in_another_colour():
    from leafpeek.plugin import Row as PanelRow
    from leafpeek.plugins.market_analyzer.main import GREEN, OWN
    game = Game()
    mine = [r for r in game.show(shop([row("Opal", 800)], "Hero A"), player="Hero A") if isinstance(r, PanelRow)][-1]
    other = [r for r in game.show(shop([row("Opal", 800)], "Seller B"), player="Hero A") if isinstance(r, PanelRow)][-1]
    unknown = [r for r in game.show(shop([row("Opal", 800)], "Seller C")) if isinstance(r, PanelRow)][-1]
    assert (mine.parts, mine.colour) == (("Your shop: 0 cheaper than usual",), OWN)
    assert (other.parts, other.colour) == (("Seller B's shop: 0 cheaper than usual",), GREEN)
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
    assert (mine.parts, mine.colour) == (("Your shop: 0 cheaper than usual",), OWN)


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
    assert (mine.parts, mine.colour) == (("Your shop: 0 cheaper than usual",), OWN)


def test_two_programs_upgrading_one_older_database_at_once_both_open_it(tmp_path, monkeypatch):
    """Between one program looking at the columns and adding the mark, another may add it: the first must still open."""
    from leafpeek.plugins.market_analyzer import store as stored
    path = tmp_path / "scans.sqlite3"
    Store(path).close()  # the other program has added the column already
    monkeypatch.setattr(stored, "_columns", lambda db, table: {"id", "seller"})  # what this one saw before that
    Store(path).close()
    monkeypatch.undo()
    assert [r[1] for r in sqlite3.connect(path).execute("pragma table_info(visits)")].count("own") == 1


def test_the_page_s_data_says_which_listings_are_the_player_s_own():
    game = Game(now=NOW)
    for seller in ("Seller A", "Seller B"):
        listed(game.store, seller, "Opal", 800, NOW - 100)
    game.show(shop([row("Opal", 900)], "Hero A"), player="Hero A")
    game.analyzer.clicked("search Opal")
    data = game.analyzer.data()
    expected = {("Seller A", None), ("Seller B", None), ("Hero A", True)}  # the first two written with no character's name known
    assert {(r["seller"], r["own"]) for r in data["stream"]} == expected
    assert {(r["seller"], r["own"]) for r in data["search"]["item"]["listings"]} == expected


def test_the_player_s_own_listings_and_sales_still_count_in_prices():
    game = Game(now=NOW)
    for seller in ("Seller A", "Seller B"):
        listed(game.store, seller, "Opal", 800, NOW - 100)
    for stock in (4, 1):  # two visits to the player's own shop, a minute apart: 3 sold between them
        game.show(shop([row("Opal", 1100, stock)], "Hero A"), player="Hero A")
        game.show(None, JOIN + 1)
        game.show(None)
    assert _own(game.store)[-2:] == [("Hero A", 1), ("Hero A", 1)]
    assert [(s["each"], s["items"]) for s in game.store.sales("Opal")] == [(1100, 3)]
    assert prices.usual(game.store, "Opal", game.now) == prices.Usual(800, "listed by 3 shops")
    assert prices.usual(game.store, "Opal", game.now, leave_out="Hero A") is None  # its own rows are not judged against themselves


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
