"""An item's two market values: "sold", what buyers paid, and "listed", what shops ask (work item
2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one; the criteria are its spec's).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from itertools import groupby
from pathlib import Path

import pytest
import yaml

from leafpeek.host import settings as declared
from leafpeek.plugin import Area
from leafpeek.plugins.market_analyzer import main, prices
from leafpeek.plugins.market_analyzer.prices import Few, FewPrices, GroupPrices, MarketValue, Values, value_words
from leafpeek.plugins.market_analyzer.store import Store
from on_overlay import on_display
from test_market_analyzer import listed, row, shop
from test_market_page import visited
from test_market_row_values import DARK, ME, covering, described, drawn_at, game_with, in_mine, labels, level, page, panel_said, rows_of, shop_of, told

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


# What the owner decided (spec section 4)

SOLD, LISTED = MarketValue(1190, "sold in 3 shops", "sold", NOW), MarketValue(1300, "listed by 3 shops")


def test_another_player_s_shop_shows_nothing_of_what_shops_ask_and_the_own_one_shows_all():
    few = Few((5.0,), "sold"), Few((7.0, 8.0), "listed")
    found = GroupPrices(Values(SOLD, LISTED), FewPrices(*few))
    assert found.beside(own=True) == found and found.beside(own=False) == GroupPrices(Values(SOLD, None), FewPrices(few[0], None))
    assert GroupPrices(Values(None, LISTED), FewPrices(None, few[1])).beside(own=False) == prices.NO_PRICES


# The words beside a row (section 5)

@pytest.mark.parametrize("values, bundled, own, sold, expected", [
    ((SOLD, LISTED), False, False, False, (("1,050, market sold 1,190", "market sold 1,190", "sold 1,190"), (), (), ())),
    ((SOLD, LISTED), False, False, True, (("1,050, market sold 1,190", "market sold 1,190", "1,050"), (), (), ())),
    ((None, LISTED), True, False, False, (("1,050 each, market listed 1,300", "market listed 1,300 each", "listed 1,300 each"), (), (), ())),
    ((None, None), False, False, True, (("1,050, market -",), (), (), ())),
    ((None, None), True, True, False, (("1,050 each, market -",), (), (), ())),
    ((SOLD, LISTED), False, True, False, (("1,050",), ("market sold 1,190, listed 1,300", "sold 1,190, listed 1,300"), ("market sold 1,190", "sold 1,190"),
                                          ("1,050, market sold 1,190", "market listed 1,300"))),
    ((SOLD, None), True, True, True, (("1,050 each",), ("market sold 1,190, listed - each",), ("market sold 1,190 each", "1,050 each"),
                                      ("1,050 each, market sold 1,190", "market listed - each"))),
    ((None, LISTED), False, True, False, (("1,050",), ("market sold -, listed 1,300", "sold -, listed 1,300"), ("market listed 1,300", "listed 1,300"),
                                          ("1,050, market sold -", "market listed 1,300")))])
def test_the_words_of_a_row_s_values(values, bundled, own, sold, expected):
    assert value_words(1050, Values(*values), bundled, own, sold) == expected


# On the game. Opal: sold 1,190 and listed 1,300, own last price 1,100, 3 days ago; Garnet: listed 450; Topaz: sold 520

WORLD = (("Opal", 1190, 1300), ("Garnet", None, 450), ("Topaz", 520, None))
DIAMOND = (("Diamond", 1_200_000, 1_350_000),)
PEARL = (("Pearl", 12_000, 13_500),)


def world(items=WORLD, sold_at=NOW - 100):
    game = game_with(row("Opal", 1100), days=3, prices_of=())
    for name, sold, asked_for in items:
        if asked_for:
            for seller in ("Seller E", "Seller F", "Seller G"):
                listed(game.store, seller, name, asked_for, NOW - 100)
        if sold:
            for seller in ("Seller P", "Seller Q", "Seller R"):
                visited(game.store, seller, sold_at, gone(sold, name=name))
    return game


def sold_row(name="Opal", each=880, **given):
    return row(name, each * given.get("per_bundle", 1), 0, sold=True, **given)


def words_at(drawn, n):
    return [d.text for d in level(drawn, n)]


SHOP = [row("Opal", 1050), row("Garnet", 430), row("Topaz", 640), row("Ruby", 77), sold_row()]
SHARED = [row("Leaf", 5, category=None), row("Blue Avenger", 1_200_000, category="Equip"), row("Blue Avenger", 1_200_000, 0, sold=True, category="Equip")]
DEPENDS = (("Leaf", 9, 9), ("Blue Avenger", 9, 9))  # enough prices of both, which say nothing of a row's own piece
ALIKE = [["-", "5, market -"], ["hover to check", "1.20M, market -"], ["hover to check", "1.20M, market -"]]  # in every shop


def test_every_kind_of_row_in_another_player_s_shop():
    """Criterion 3."""
    drawn = drawn_at(world(), *SHOP)
    assert [words_at(drawn, n) for n in range(5)] == [
        ["-12%", "1,050, market sold 1,190", "yours 1,100, 3d ago"], ["-", "430, market -"], ["+23%", "640, market sold 520"], ["-", "77, market -"],
        ["880, market sold 1,190"]]
    assert [(d.text, d.x, d.y, d.colour, d.background) for d in level(drawn, 1)][0] == ("-", 339, 218 + 40, main.BLACK, main.WHITE)  # neither good nor bad
    assert [(d.x, d.y, d.colour) for d in level(drawn, 2)][0] == (339, 218 + 80, main.BAD_FULL)
    (percent, values, own), (dark,) = level(drawn, 0), level(drawn, 4)
    assert percent.y == values.y == pytest.approx(224 - main.TALL * 10) and own.y == pytest.approx(224) and (dark.colour, dark.background) == tuple(DARK.values())
    assert panel_said(drawn)[-1] == "Seller D's shop: 1 good and 1 bad deal"
    assert [words_at(drawn_at(world(DEPENDS), *SHARED), n) for n in range(3)] == ALIKE


def test_a_row_alone_on_its_line_and_a_cheap_sold_row_that_is_no_deal():
    """Criterion 3's places."""
    drawn = drawn_at(world(), row("Topaz", 640), row("Opal", 1050), sold_row(each=10))
    assert [(d.text, d.x, d.y) for d in level(drawn, 0)][0] == ("+23%", 339, 218)
    assert panel_said(drawn)[-1] == "Seller D's shop: 1 good and 1 bad deal"


def test_every_kind_of_row_in_the_player_s_own_shop():
    """Criterion 4."""
    drawn = in_mine(world(), *SHOP)
    assert [words_at(drawn, n) for n in range(5)] == [
        ["-12%", "1,050", "market sold 1,190, listed 1,300"], ["-", "430", "market sold -, listed 450"], ["+23%", "640", "market sold 520, listed -"], ["-", "77, market -"],
        ["880", "market sold 1,190, listed 1,300"]]
    percent, recorded, both = level(drawn, 0)
    assert percent.y == recorded.y == pytest.approx(210.4, abs=0.05) and (both.x, both.y) == (339, pytest.approx(224)) and percent.colour == main.BLACK
    assert all((d.colour, d.background) == tuple(DARK.values()) for d in level(drawn, 4)) and panel_said(drawn)[-1] == "Your shop"
    assert [words_at(in_mine(world(DEPENDS), *SHARED), n) for n in range(3)] == ALIKE
    assert told(in_mine(world(), row("Garnet", 90_000, per_bundle=200))) == ["-", "450 each", "market sold -, listed 450 each"]


def test_a_price_far_below_what_shops_ask_is_no_deal_without_a_sold_value():
    """Criterion 5: the owner, 23 December 2026: "Sale price or "-" if not enough sales data"."""
    for own in (False, True):
        drawn = (in_mine if own else drawn_at)(world(), row("Garnet", 10), row("Garnet", 45_000))
        assert [words_at(drawn, n)[0] for n in range(2)] == ["-", "-"] and {d.colour for d in labels(drawn)} == {main.BLACK}
        assert panel_said(drawn)[-1] == ("Your shop" if own else "Seller D's shop: 0 good and 0 bad deals")


def test_a_row_without_a_percent_reaches_the_page_s_open_shop():
    """Criterion 5, from the plugin to the page: the percent is the game's, and no listed value gets there from another player's shop."""
    game = world()
    cells = rows_of(page(game, shop_of(*SHOP[:3])))
    assert [c[1] if isinstance(c[1], str) else c[1]["text"] for c in cells] == ["-12%", "–", "+23%"]
    assert [words_at(game.drawn, n)[0] for n in range(3)] == ["-12%", "-", "+23%"]
    assert [c[3].get("price") for c in cells] == [1190, None, 520] and cells[1][3] == {"text": "–", "note": "too few seen sold"}


@pytest.mark.parametrize("own", [False, True])
def test_the_sign_for_too_few_sales_takes_no_other_label_s_room(own):
    """At every width and text size a row says word for word what it says without the sign, which stands first where it stands."""
    game, alone = world((("Garnet", None, 450), ("Opal", None, 1300))), 0
    for text_size in [0.6 + 0.1 * n for n in range(20)]:
        for width in range(230, 513, 6):
            game.area = Area(100, 50, width, 400, "", 1)
            rows = row("Opal", 1050), row("Garnet", 430), sold_row("Garnet", 430)
            with_it, without = ((in_mine if own else drawn_at)(game, *rows, text_size=text_size, deals=deals) for deals in (True, False))
            for n in range(3):
                said, bare = words_at(with_it, n), words_at(without, n)
                assert said in (bare, ["-", *bare]) and "-" not in bare and (n < 2 or said == bare), (text_size, width, said, bare)
                alone += said == ["-"]
    assert alone  # where nothing else has room


@pytest.mark.parametrize("own", [False, True])
def test_the_sign_for_too_few_sales_does_not_lie_on_a_description(own):
    """A percent does, since it says something."""
    open_now = Area(100, 50, 900, 700, "", 1), [described("Opal", 100, 250, height=60)]
    drawn = (in_mine if own else drawn_at)(world(), *[row("Garnet", 430)] * 3, row("Opal", 1050), descriptions=open_now)
    assert [words_at(drawn, n) for n in (1, 2)] == [[], []] and words_at(drawn, 3) == ["-12%"]


@pytest.mark.parametrize("text_size, own, expected", [
    (1.33, True, ["-13%", "sold 1.20M, listed 1.35M"]), (1.5, True, ["sold 1.20M, listed 1.35M"]), (2, True, ["-13%", "sold 1.20M"]), (1.5, False, ["-13%", "market sold 1.20M"])])
def test_what_is_left_beside_a_row_for_sale_when_the_text_is_large(text_size, own, expected):
    """Criterion 6."""
    assert told((in_mine if own else drawn_at)(world(DIAMOND), row("Diamond", 1_050_000), text_size=text_size)) == expected


def test_the_value_left_in_the_own_shop_is_the_one_the_percent_compares_with():
    assert told(in_mine(world(DIAMOND), row("Diamond", 1_050_000), text_size=2)) == ["-13%", "sold 1.20M"]
    assert told(in_mine(world((("Diamond", 1_200_000, None),)), row("Diamond", 1_050_000), text_size=2.2)) == ["-13%", "sold 1.20M"]
    assert told(in_mine(world((("Diamond", None, 1_350_000),)), row("Diamond", 1_050_000), text_size=2.2)) == ["-", "listed 1.35M"]  # the one that is known


@pytest.mark.parametrize("text_size, per_bundle, expected", [
    (1.3, 1, ["11,000, market sold 12,000", "market listed 13,500"]), (1.2, 200, ["11,000 each, market sold 12,000", "market listed 13,500 each"]),
    (1.33, 1, ["market sold 12,000"])])
def test_what_is_left_beside_a_sold_row_when_the_text_is_large(text_size, per_bundle, expected):
    """Criterion 6."""
    assert told(in_mine(world(PEARL), sold_row("Pearl", 11_000, per_bundle=per_bundle), text_size=text_size)) == expected


@pytest.mark.parametrize("sold, asked_for, each", [(1190, 1300, 1050), (12_000, 13_500, 11_000), (88_888, 99_999, 88_888), (1_200_000, 1_350_000, 1_050_000),
                                                   (88_800_000, 99_900_000, 88_800_000)])
def test_both_values_stay_in_the_own_shop_up_to_a_text_size_of_132_percent(sold, asked_for, each):
    """Criterion 6."""
    game = world((("Pearl", sold, asked_for),))
    for text_size in [0.6 + 0.04 * n for n in range(18)] + [1.32]:
        for bundle in (1, 200):
            drawn = in_mine(game, row("Pearl", each * bundle, per_bundle=bundle), sold_row("Pearl", each, per_bundle=bundle), text_size=text_size)
            for n in (0, 1):
                said = " ".join(words_at(drawn, n))
                assert f"sold {prices.brief(sold)}" in said and f"listed {prices.brief(asked_for)}" in said, (text_size, bundle, n, said)
            assert len(level(drawn, 0)) == 3 and len(level(drawn, 1)) == 2 and "market" in words_at(drawn, 1)[0] + words_at(drawn, 1)[1]


@pytest.mark.parametrize("own", [False, True])
def test_no_label_leaves_the_area_and_none_beside_a_sold_row_reads_as_its_own_price(own):
    """Criterion 7."""
    for items, name, each in ((WORLD, "Opal", 1050), (PEARL, "Pearl", 11_000), (DIAMOND, "Diamond", 1_050_000)):
        game = world(items)
        for text_size in [0.6 + 0.1 * n for n in range(20)]:
            for width, height in ((230, 400), (300, 400), (360, 400), (430, 400), (512, 400), (512, 206), (512, 180)):
                game.area = Area(100, 50, width, height, "", 1)
                drawn = labels((in_mine if own else drawn_at)(game, row(name, each), sold_row(name, each), text_size=text_size))
                for d in drawn:
                    assert d.x + main.wide(d.text, d.text.endswith("%")) * d.size <= 100 + width + 1e-9 and d.y + main.TALL * d.size <= 50 + height + 1e-9
                dark = [d.text for d in drawn if d.background == main.SOLD_BACKING]
                assert not [text for text in dark if text.startswith(("sold", "listed"))]


@pytest.mark.parametrize("name, each", [("Opal", 1050), ("Garnet", 430), ("Topaz", 640)])
def test_a_single_value_beside_the_own_shop_s_percent_is_the_one_it_compares_with(name, each):
    """At every width and text size. A lower line with the listed value alone would else stand below a percent that compares with the sold one."""
    game, alone = world(), set()
    for text_size in [0.6 + 0.1 * n for n in range(20)]:
        for width in range(230, 513, 6):
            game.area = Area(100, 50, width, 400, "", 1)
            said = " ".join(told(in_mine(game, row(name, each), text_size=text_size)))
            values_said = [what for what in ("sold", "listed") if what in said]
            if "%" in said and len(values_said) == 1:
                alone.add(values_said[0])
    assert alone == (set() if name == "Garnet" else {"sold"})  # Garnet has a listed value only, so no percent


@pytest.mark.parametrize("own", [False, True])
def test_the_settings_turn_off_the_values_or_the_percent(own):
    """Criterion 7."""
    show = in_mine if own else drawn_at
    yours = [] if own else ["yours 1,100, 3d ago"]
    assert told(show(world(), row("Opal", 1050), values=False)) == ["-12%", *yours]
    assert told(show(world(), row("Opal", 1050), deals=False)) == (["1,050", "market sold 1,190, listed 1,300"] if own else ["1,050, market sold 1,190", *yours])


def test_the_sell_dialog_covers_both_lines_of_the_own_shop():
    """Both lines are there, then none, and then again both."""
    game, rows = world(), [row("Opal", 1050 + n) for n in range(6)]

    def drawn(*hidden):
        game.now += 0.5
        return on_display(game.analyzer.rows(replace(game.state({**covering(rows, *hidden), "seller": ME}, player=ME), text_size=1.0), {}))

    both = drawn()
    assert [len(level(both, n)) for n in range(6)] == [3] * 6 and told(drawn(0, 1, 2)) == [] and labels(drawn()) == labels(both)


# The row under the mouse (criterion 12)

def by_height(own, sold, text_size, n):
    """What the row at place `n` says while the mouse is on the second of three, by how far down that row it is: (from, to, the texts)."""
    rows = [row("Opal", 1050, 1), sold_row() if sold else row("Opal", 1050, 2), row("Opal", 1050, 3)]
    found = []
    for down in range(36):
        open_now = Area(100, 50, 900, 700, "", 1), [described("Opal", 100, 156 + 40 + down + 36, equipment=False)]
        found.append((down, words_at((in_mine if own else drawn_at)(world(), *rows, text_size=text_size, descriptions=open_now), n)))
    return [(some[0][0], some[-1][0], said) for said, some in ((said, list(some)) for said, some in groupby(found, key=lambda one: one[1]))]


BOTH = ["-12%", "1,050", "market sold 1,190, listed 1,300"]
ONE_LINE = ["-12%", "market sold 1,190, listed 1,300"]


@pytest.mark.parametrize("text_size, one_from, two_from", [(1, 3, 9), (1.32, 6, 13)])
def test_the_hovered_row_of_the_own_shop_keeps_what_the_description_leaves_free(text_size, one_from, two_from):
    one_line = ONE_LINE if text_size == 1 else ["-12%", "sold 1,190, listed 1,300"]
    assert by_height(True, False, text_size, 1) == [(0, one_from - 1, ["-12%"]), (one_from, two_from - 1, one_line), (two_from, 35, BOTH)]
    dark = [(0, one_from - 1, []), (one_from, two_from - 1, ["market sold 1,190, listed 1,300"]), (two_from, 35, ["880", "market sold 1,190, listed 1,300"])]
    assert by_height(True, True, text_size, 1) == dark
    for sold in (False, True):
        assert by_height(True, sold, text_size, 0) == [(0, 35, BOTH)] and by_height(True, sold, text_size, 2) == [(0, 35, ["-12%"])]


def test_the_mark_of_equipment_is_there_or_gone_with_its_row_under_a_description():
    rows = [row("Opal", 1050), row("Blue Avenger", 1_200_000, category="Equip"), row("Opal", 1060)]
    marked = ["hover to check", "1.20M, market -"]
    for own in (False, True):
        for down, expected in ((0, []), (20, marked)):
            open_now = Area(100, 50, 900, 700, "", 1), [described("Opal", 100, 156 + 40 + down + 36, equipment=False)]
            assert words_at((in_mine if own else drawn_at)(world(), *rows, descriptions=open_now), 1) == expected


# How often the records are read (criterion 11, on the game)

def reads(monkeypatch, store):
    """The questions for an item's listings and sales from now on, as they come: (which, the item)."""
    asked = []
    for which in ("listings", "sales"):
        monkeypatch.setattr(store, which, lambda name=None, *given, real=getattr(store, which), which=which, **more: asked.append((which, name)) or real(name, *given, **more))
    return asked


@pytest.mark.parametrize("own", [False, True])
def test_the_records_of_an_item_are_read_once_until_a_write_or_for_a_minute(monkeypatch, own):
    game = world()
    rows = [row("Opal", 1050), row("Garnet", 430), row("Opal", 1060)]

    def drawings():
        for _ in range(4):
            (in_mine if own else drawn_at)(game, *rows)
            game.now += 0.1

    drawings()  # the open shop itself is written here
    game.store.changes += 1
    asked = reads(monkeypatch, game.store)
    once = [("listings", "Garnet"), ("listings", "Opal"), ("sales", "Garnet"), ("sales", "Opal")]
    drawings()
    assert sorted(asked) == once
    game.store.changes += 1  # a write
    drawings()
    assert sorted(asked) == sorted(once * 2)
    game.analyzer._kept = (game.analyzer._kept[0], game.now - 60, *game.analyzer._kept[2:])  # a minute has passed
    drawings()
    assert sorted(asked) == sorted(once * 3)


# What was there before (criterion 10): no setting is lost, and nothing more is stored

SCHEMA_BEFORE = """
create table if not exists visits (id integer primary key, seller text not null, server text, channel integer, map text,
    title text, started real not null, seen real not null, finished integer not null, own integer);
create table if not exists listings (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    rows integer not null, was real);
create table if not exists sales (visit integer not null references visits(id), name text not null, item_id integer,
    category text, each real not null, items integer not null, time real not null);
create table if not exists checks (visit integer not null references visits(id), name text not null, item_id integer,
    price integer not null, per_bundle integer not null, stats text not null, slots integer not null, improved integer, gender text,
    type text, read real not null, ended real, sold integer not null, slot integer);
create table if not exists slots (visit integer not null references visits(id), slot integer not null, certain integer not null, name text,
    item_id integer, price integer, per_bundle integer, count integer, sold integer, seen real not null, read real,
    primary key (visit, slot));
create index if not exists listings_by_name on listings(name);
create index if not exists sales_by_name on sales(name);
create index if not exists checks_by_name on checks(name);
create index if not exists checks_by_visit on checks(visit);
create index if not exists visits_by_shop on visits(seller, server, finished);
"""  # as the code just before this item made them
FIRST_SCHEMA = """
create table visits (id integer primary key, seller text not null, server text, channel integer, map text, title text, started real not null, seen real not null,
    finished integer not null);
create table listings (visit integer not null references visits(id), name text not null, item_id integer, category text, price integer not null, per_bundle integer not null,
    count integer not null, sold integer not null, rows integer not null, was real);
create table sales (visit integer not null references visits(id), name text not null, item_id integer, category text, each real not null, items integer not null, time real not null);
"""  # as the first Market Analyzer made them


def database(path, schema):
    """Three shops that each have an item for sale at 900 and sold one at 800."""
    db = sqlite3.connect(path)
    with db:
        db.executescript(schema)
        for n in (1, 2, 3):
            db.execute("insert into visits (id, seller, title, started, seen, finished) values (?, ?, 't', ?, ?, 1)", (n, f"Shop {n}", NOW - 100, NOW - 100))
            for price, sold in ((900, 0), (800, 1)):
                db.execute("insert into listings values (?, 'Opal', null, 'Etc', ?, 1, 1, ?, 1, null)", (n, price, sold))
    db.close()


def tables(path):
    db = sqlite3.connect(path)
    try:
        return db.execute("select type, name, sql from sqlite_master order by name").fetchall()
    finally:
        db.close()


@pytest.mark.parametrize("opening", [Store, Store.read_only])
@pytest.mark.parametrize("schema", [SCHEMA_BEFORE, FIRST_SCHEMA])
def test_an_older_database_gives_both_values_and_gets_no_table_or_column_for_them(tmp_path, schema, opening):
    path = tmp_path / "scans.sqlite3"
    database(path, schema)
    before = tables(path)
    store = opening(path)
    try:
        assert values(store) == ((800, "sold in 3 shops"), (900, "listed by 3 shops"))
    finally:
        store.close()
    if opening == Store.read_only:
        assert tables(path) == before
    elif schema is SCHEMA_BEFORE:  # an index is neither, and the number of pages is of a later item
        assert [(kind, name, sql and sql.replace(", pages integer", "")) for kind, name, sql in tables(path) if kind != "index"] == [one for one in before if one[0] != "index"]
    else:  # only what earlier items add
        db = sqlite3.connect(path)
        added = {table: [column[1] for column in db.execute(f"pragma table_info({table})")][count:] for table, count in (("visits", 9), ("listings", 10), ("sales", 7))}
        db.close()
        assert added == {"visits": ["own", "pages"], "listings": [], "sales": []}
        assert {name for kind, name, _ in tables(path) if kind == "table"} == {"visits", "listings", "sales", "checks", "slots"}


def test_a_settings_file_from_before_keeps_every_value(tmp_path):
    """Each with another value than its default; the names that are no setting any more stay in the file, where the overlay's first start finds them."""
    old = {"show_deals": False, "show_values": False, "show_own_prices": False, "show_checks": False}
    kept = {"good_deal_percent": -25, "bad_deal_percent": 40, "lookback_days": 30}
    path = tmp_path / "market_analyzer.yaml"
    path.write_text(yaml.safe_dump(old | kept), encoding="utf-8")
    block = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]
    found, problems = declared.declarations(block, "market_analyzer")
    file = declared.File(path, "settings/market_analyzer.yaml", "Market Analyzer", found)
    assert problems == [] == file.open() and file.values == kept and set(kept) == set(main.DEFAULTS)
    assert yaml.safe_load(path.read_text(encoding="utf-8")) == old | kept
    assert all(kept[name] != default for name, default in main.DEFAULTS.items())
